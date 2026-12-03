"""Non-blocking camera worker for the Qt dashboard."""
from __future__ import annotations

import logging
from threading import Event
from typing import Optional

import config
from gesture_classifier import Gesture, classify_gesture
from gesture_detector import HandDetector

try:
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtGui import QImage
except ImportError:  # Keeps non-GUI unit tests importable before GUI setup.
    QThread = object  # type: ignore[assignment,misc]


class CameraWorker(QThread):  # type: ignore[misc]
    """Own the OpenCV camera and emit annotated frames without blocking Qt."""

    frame_ready = Signal(QImage)
    prediction_ready = Signal(object, bool)
    camera_error = Signal(str)
    camera_started = Signal()
    camera_stopped = Signal()

    def __init__(self, camera_index: int = config.CAMERA_INDEX) -> None:
        super().__init__()
        self._camera_index = camera_index
        self._stop_requested = Event()

    def stop(self) -> None:
        """Request a safe stop; the run loop releases resources itself."""
        self._stop_requested.set()

    def run(self) -> None:
        try:
            import cv2
        except ImportError:
            self.camera_error.emit("OpenCV is not installed. Run: pip install -r requirements.txt")
            self.camera_stopped.emit()
            return

        camera = cv2.VideoCapture(self._camera_index)
        if not camera.isOpened():
            self.camera_error.emit(f"Could not open camera index {self._camera_index}")
            camera.release()
            self.camera_stopped.emit()
            return

        detector: Optional[HandDetector] = None
        try:
            detector = HandDetector(
                config.HAND_MODEL_PATH,
                config.MAX_NUM_HANDS,
                config.MEDIAPIPE_DETECTION_CONFIDENCE,
                config.MEDIAPIPE_TRACKING_CONFIDENCE,
            )
            logging.info("Camera and MediaPipe initialized")
            self.camera_started.emit()
            while not self._stop_requested.is_set():
                ok, frame = camera.read()
                if not ok or frame is None:
                    self.camera_error.emit("Camera frame could not be read; camera stopped")
                    break
                landmarks = detector.detect(frame)
                gesture = classify_gesture(landmarks) if landmarks else Gesture.UNKNOWN
                self.prediction_ready.emit(gesture, landmarks is not None)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width, channels = rgb.shape
                image = QImage(rgb.data, width, height, channels * width, QImage.Format.Format_RGB888).copy()
                self.frame_ready.emit(image)
        except Exception as exc:  # Camera/task errors must not take down the dashboard.
            logging.exception("Camera worker failed")
            self.camera_error.emit(str(exc))
        finally:
            if detector is not None:
                detector.close()
            camera.release()
            self.camera_stopped.emit()
