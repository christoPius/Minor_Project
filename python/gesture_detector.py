"""MediaPipe Hand Landmarker wrapper, separate from rules and networking."""
from __future__ import annotations

from pathlib import Path
import time
from typing import Any, Optional


HAND_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
    (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
)


class HandDetector:
    """Detect and draw the first hand found in a BGR OpenCV frame.

    Uses MediaPipe's current Tasks API. The required model is a local file, so
    no cloud service is used while recognizing gestures.
    """

    def __init__(self, model_path: Path, max_num_hands: int, detection_confidence: float, tracking_confidence: float) -> None:
        if not model_path.is_file():
            raise RuntimeError(
                f"MediaPipe hand model is missing: {model_path}. "
                "Download it using the README setup command."
            )
        try:
            from mediapipe.tasks.python.core.base_options import BaseOptions
            from mediapipe.tasks.python.vision.core.image import Image, ImageFormat
            from mediapipe.tasks.python.vision.core.vision_task_running_mode import VisionTaskRunningMode
            from mediapipe.tasks.python.vision.hand_landmarker import HandLandmarker, HandLandmarkerOptions
        except ImportError as exc:
            raise RuntimeError("MediaPipe is not installed. Run: pip install -r requirements.txt") from exc
        self._Image = Image
        self._ImageFormat = ImageFormat
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=VisionTaskRunningMode.VIDEO,
            num_hands=max_num_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self._hands = HandLandmarker.create_from_options(options)
        self._last_timestamp = 0

    def detect(self, frame: Any) -> Optional[list[Any]]:
        """Return 21 landmarks for the first detected hand, or None."""
        import cv2

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self._Image(image_format=self._ImageFormat.SRGB, data=rgb_frame)
        timestamp = max(self._last_timestamp + 1, int(time.monotonic() * 1000))
        self._last_timestamp = timestamp
        result = self._hands.detect_for_video(image, timestamp)
        if not result.hand_landmarks:
            return None
        landmarks = list(result.hand_landmarks[0])
        height, width = frame.shape[:2]
        points = [(int(landmark.x * width), int(landmark.y * height)) for landmark in landmarks]
        for start, end in HAND_CONNECTIONS:
            cv2.line(frame, points[start], points[end], (0, 255, 0), 2)
        for point in points:
            cv2.circle(frame, point, 3, (0, 0, 255), -1)
        return landmarks

    def close(self) -> None:
        self._hands.close()
