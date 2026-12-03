"""User-configurable values for the desktop application.

Environment variables are supported for local configuration without editing this
file: ESP32_IP, ESP32_PORT, CAMERA_INDEX, and GESTURE_STABLE_FRAMES.
"""
from __future__ import annotations

import os
from pathlib import Path


CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
ESP32_IP = os.getenv("ESP32_IP", "192.168.1.100")
ESP32_PORT = int(os.getenv("ESP32_PORT", "80"))
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "2"))

GESTURE_STABLE_FRAMES = int(os.getenv("GESTURE_STABLE_FRAMES", "4"))
GESTURE_COMMAND_COOLDOWN_SECONDS = float(os.getenv("GESTURE_COMMAND_COOLDOWN_SECONDS", "1.5"))
MAX_NUM_HANDS = int(os.getenv("MAX_NUM_HANDS", "1"))
MEDIAPIPE_DETECTION_CONFIDENCE = float(os.getenv("MEDIAPIPE_DETECTION_CONFIDENCE", "0.65"))
MEDIAPIPE_TRACKING_CONFIDENCE = float(os.getenv("MEDIAPIPE_TRACKING_CONFIDENCE", "0.65"))
# Download this local model once as documented in README.md. Override its path
# with HAND_MODEL_PATH if you keep it elsewhere.
HAND_MODEL_PATH = Path(os.getenv("HAND_MODEL_PATH", Path(__file__).resolve().parents[1] / "models" / "hand_landmarker.task"))

WINDOW_NAME = "Gesture-Controlled Device Dashboard"
