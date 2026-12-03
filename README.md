# Gesture-Controlled Device

A desktop, touchless control demonstration. OpenCV and MediaPipe detect a hand, classify its gesture, stabilize predictions, and update two **local simulated** device states in a PySide6 dashboard. No ESP32 connection is attempted by this version.

## Current gesture mapping

The existing rule-based classifier is retained. It uses PIP joint angles and palm-size-normalized distances from MediaPipe's 21 landmarks.

| Gesture | Meaning | Dashboard action |
| --- | --- | --- |
| One raised index finger | `ONE_FINGER` | Select Device 1 |
| Two raised fingers / V sign | `TWO_FINGERS` | Select Device 2 |
| Open palm | `OPEN_PALM` | Turn selected device ON (simulated) |
| Closed fist | `FIST` | Turn selected device OFF (simulated) |
| No hand or unclear pose | `UNKNOWN` / `NONE` | Ignored |

Device selection, open-palm, and fist gestures are all stabilized before the command layer sees them. The dashboard never presents simulated state as a confirmed physical-device state.

## Architecture

```text
Camera worker (OpenCV + MediaPipe) -> classifier -> GestureStabilizer
    -> local DeviceCommandHandler -> PySide6 dashboard / activity history
```

The camera worker runs outside the GUI thread. Gesture classification, stabilization, command handling, and UI are separate modules. A future hardware adapter can be attached to the command layer without changing the dashboard.

## Installation

Requirements: Python 3.10+ and a webcam. From the repository root:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Download the MediaPipe model once:

```bash
mkdir -p models
curl -L -o models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
```

## Run the dashboard

```bash
source venv/bin/activate
python3 python/main.py
```

Select **Start Camera**. The dashboard displays the annotated live feed, raw detected gesture, accepted stabilized gesture, and the command interpretation. Press **Stop Camera** before changing cameras, or close the window for a graceful shutdown.

## Configuration

Edit [python/config.py](python/config.py), or set environment variables before starting:

- `CAMERA_INDEX` (default `0`)
- `GESTURE_STABLE_FRAMES` (default `4`)
- `GESTURE_COMMAND_COOLDOWN_SECONDS` (default `1.5`)
- `MEDIAPIPE_DETECTION_CONFIDENCE` and `MEDIAPIPE_TRACKING_CONFIDENCE` (default `0.65`)
- `HAND_MODEL_PATH` for a custom local model path

Example:

```bash
CAMERA_INDEX=1 GESTURE_STABLE_FRAMES=5 GESTURE_COMMAND_COOLDOWN_SECONDS=2 python3 python/main.py
```

## Tests

These tests require no camera and no ESP32:

```bash
python3 -m pytest -q
python3 -m compileall python tests
```

They cover gesture classification, stabilization, cooldown behavior, unknown gestures, temporary no-hand frames, independent simulated device state, and the existing HTTP client module. The camera and GUI are not claimed as physically verified unless run on a machine with a camera and display server.

## Troubleshooting

- **Camera cannot open:** close other camera apps, try `CAMERA_INDEX=1`, and grant Camera permission to VS Code or Terminal in macOS System Settings → Privacy & Security → Camera.
- **Missing hand model:** run the `curl` command above, or set `HAND_MODEL_PATH` to a valid `.task` file.
- **MediaPipe error:** activate the virtual environment and run `pip install -r requirements.txt` again.
- **Gestures are unstable:** improve lighting, show the full hand, hold a pose briefly, or raise `GESTURE_STABLE_FRAMES`.
- **Repeated actions:** increase `GESTURE_COMMAND_COOLDOWN_SECONDS`. Held gestures are also ignored after their first accepted action.

## Safety

This version is simulation-only; it does not control hardware. If hardware support is added later, first test with LEDs or low-voltage loads. Do not wire mains AC directly to a development board.
