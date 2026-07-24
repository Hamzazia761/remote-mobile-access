# Remote Mobile Access

Turn an Android phone's camera into a normal Linux webcam device (`/dev/videoX`),
streamed live over WiFi -- no proprietary camera app, no root, no cable required
after the initial pairing. Once set up, the phone's camera works with
**anything** that can read a standard V4L2 device: OpenCV, ffmpeg, GStreamer,
VLC, browser `getUserMedia`, video-calling apps, computer-vision pipelines, etc.

This uses only two well-known, open-source tools: **ADB** (Android Debug
Bridge, official Google tooling) and **[scrcpy](https://github.com/Genymobile/scrcpy)**
(open-source Android screen mirroring, which has a `--v4l2-sink` mode built
for exactly this use case).

A small Python script (`test_stream.py`) is included to verify the video link
itself is healthy -- frame rate, dropped frames -- before you build anything
on top of it.

## Why not just install a dedicated "IP camera" app?

You can -- `test_stream.py` also supports a plain IP-Webcam-style HTTP URL as
a source, which is the simpler option if you're not on Linux or don't want to
set up `v4l2loopback`. The ADB + scrcpy route documented here avoids
installing a third-party app on the phone at all, uses tooling most
developers already trust, and exposes the feed as a *real* webcam device
rather than a network URL your application has to know how to parse.

## Requirements

- An Android phone with **Developer Options** enabled
- A Linux computer (for the virtual-webcam route; the IP-Webcam-URL route
  works on any OS)
- `adb`, `scrcpy`, and `v4l2loopback-dkms` installed
- Both devices on the same WiFi network (or a USB cable, if you'd rather stay wired)

```bash
# Debian/Ubuntu
sudo apt install adb scrcpy v4l2loopback-dkms
```

## Setup

### 1. Enable Developer Options + USB debugging (on the phone)

Settings -> About Phone -> tap **Build Number** seven times -> back out to
Settings -> **Developer Options** -> enable **USB debugging**.

### 2. Pair over USB, then confirm the connection

Plug the phone in with a USB cable, then:

```bash
adb devices
```

Accept the "Allow USB debugging?" prompt on the phone. Run `adb devices`
again -- it should now list the device as `device`, not `unauthorized`.

### 3. Switch to wireless

```bash
adb tcpip 5555
adb connect <phone-ip>:5555
```

Find `<phone-ip>` under Settings -> About Phone -> Status -> IP address (or
Settings -> WiFi -> tap your network). Run `adb devices` again to confirm --
it should show `<phone-ip>:5555   device`. The USB cable can come out now.

### 4. Create the virtual webcam device

```bash
sudo modprobe v4l2loopback video_nr=10 card_label="AndroidCam" exclusive_caps=1
ls /dev/video10   # should now exist
```

If `modprobe` fails, a reboot after installing `v4l2loopback-dkms` is usually
what's missing (it needs to build against your running kernel).

### 5. Start scrcpy as a webcam sink

```bash
scrcpy --v4l2-sink=/dev/video10 --no-video-playback
```

Leave this running in its own terminal -- it's what's actively feeding
`/dev/video10`. A small scrcpy control window will appear; that's normal and
unrelated to the actual video content. Open whatever camera app you want on
the phone now so there's a live image to test against.

### 6. Verify frames are arriving

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python3 test_stream.py --source /dev/video10 --show
```

You should see frame counts and an average FPS print every couple of
seconds, and (with `--show`) a live preview window. From here, `/dev/video10`
behaves exactly like a normal plugged-in webcam to any other program --
`cv2.VideoCapture(9)`/`cv2.VideoCapture("/dev/video10")`, `ffplay /dev/video10`,
a browser's camera picker, etc.

## Troubleshooting

- **`adb devices` shows nothing, or `unauthorized`/`offline`** -- reconnect
  the USB cable and accept the on-phone prompt again; re-run
  `adb connect <phone-ip>:5555`.
- **`modprobe v4l2loopback` fails** -- confirm `v4l2loopback-dkms` actually
  built for your current kernel (`dkms status`), reboot if you just installed it.
- **`scrcpy` exits immediately with no error** -- run `adb devices` again;
  the wireless connection may have dropped. Reconnect and retry.
- **Permission denied on `/dev/videoX`** -- check `ls -l /dev/videoX`; you
  may need to add your user to the `video` group (`sudo usermod -aG video $USER`,
  then log out/in).
- **Video is laggy / feels delayed** -- this is almost always a buffering
  issue, not a network one. `test_stream.py` already sets
  `CAP_PROP_BUFFERSIZE` to 1 for this reason -- apply the same in whatever
  you build on top of it.

## License

MIT -- see [LICENSE](LICENSE).
