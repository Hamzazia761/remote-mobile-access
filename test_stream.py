"""
Confirm a phone's video feed is reachable from this computer and frames are
actually arriving, before wiring it into anything else. This only measures
connection health, frame rate, and dropped reads -- keeping that isolated
from whatever you build on top of it makes network problems and
application problems easy to tell apart.

Two source types are supported via --source:
  - An IP Webcam-style URL, e.g. http://192.168.1.42:8080 (script appends /video)
  - A V4L2 device path, e.g. /dev/video10 (the scrcpy --v4l2-sink virtual webcam route --
    see README.md for the full setup)

Usage:
  python test_stream.py --source http://192.168.1.42:8080
  python test_stream.py --source /dev/video10
  python test_stream.py --source /dev/video10 --show   # also opens a live preview window
"""

import argparse
import time

import cv2


def main():
    parser = argparse.ArgumentParser(description="Confirm a video source is reachable and measure basic health.")
    parser.add_argument("--source", required=True,
                         help="An IP Webcam base URL (http://<ip>:<port>) or a V4L2 device path (/dev/videoX)")
    parser.add_argument("--show", action="store_true", help="Also open a window showing the live feed")
    parser.add_argument("--seconds", type=float, default=15.0, help="How long to sample before reporting stats")
    parser.add_argument("--window-width", type=int, default=960, help="Preview window width in pixels (--show only)")
    parser.add_argument("--window-height", type=int, default=540, help="Preview window height in pixels (--show only)")
    args = parser.parse_args()

    is_url = args.source.startswith(("http://", "https://", "rtsp://"))
    video_source = args.source.rstrip("/") + "/video" if is_url else args.source
    print(f"Connecting to {video_source} ...")

    cap = cv2.VideoCapture(video_source)
    # Keep this small -- otherwise OpenCV/FFmpeg will happily buffer several
    # seconds of video, and "live" quietly turns into "watching the past".
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        if is_url:
            raise SystemExit(
                f"Could not open {video_source}.\n"
                f"Check that: (1) the phone and this computer are on the same WiFi network, "
                f"(2) the IP Webcam app's server is actually running (screen should show "
                f"a live preview + the URL), (3) the IP/port in --source match what the app shows, "
                f"and (4) no firewall on this computer is blocking outbound connections on that port."
            )
        raise SystemExit(
            f"Could not open {video_source}.\n"
            f"Check that: (1) the v4l2loopback module is loaded (`lsmod | grep v4l2loopback`), "
            f"(2) scrcpy --v4l2-sink is actually running in another terminal right now, "
            f"(3) the device number matches (`v4l2-ctl --list-devices`), "
            f"and (4) your user has permission to read {video_source} (check `ls -l {video_source}`)."
        )

    window_name = "Video source (press q to quit early)"
    if args.show:
        # WINDOW_NORMAL makes it resizable and scales the frame to fit whatever
        # size we set, instead of always opening at the source's native
        # resolution (which can easily be larger than the screen for a
        # modern phone camera).
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, args.window_width, args.window_height)

    print("Connected. Reading frames for", args.seconds, "seconds...")
    n_frames = 0
    n_failures = 0
    frame_shape = None
    t_start = time.time()
    last_report = t_start

    try:
        while time.time() - t_start < args.seconds:
            ok, frame = cap.read()
            if not ok:
                n_failures += 1
                continue
            n_frames += 1
            frame_shape = frame.shape

            if args.show:
                cv2.imshow(window_name, frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            now = time.time()
            if now - last_report >= 2.0:
                elapsed = now - t_start
                print(f"  {elapsed:5.1f}s: {n_frames} frames received "
                      f"({n_frames / elapsed:.1f} fps avg), {n_failures} failed reads")
                last_report = now
    finally:
        cap.release()
        if args.show:
            cv2.destroyAllWindows()

    elapsed = time.time() - t_start
    print("\n--- Summary ---")
    print(f"Duration: {elapsed:.1f}s")
    print(f"Frames received: {n_frames} ({n_frames / elapsed:.1f} fps average)")
    print(f"Failed reads: {n_failures}")
    print(f"Frame shape: {frame_shape}")
    if n_frames == 0:
        print("\nNo frames were received -- the connection opened but never yielded a "
              "frame. Try --show to see if a window opens at all, and double check the "
              "app/scrcpy is still actually running.")
    else:
        print("\nStream is reachable and frames are arriving -- ready to build on top of.")


if __name__ == "__main__":
    main()
