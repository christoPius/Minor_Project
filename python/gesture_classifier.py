"""Rule-based gesture classification from MediaPipe's 21 hand landmarks."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import acos, sqrt
from typing import Protocol, Sequence


class LandmarkLike(Protocol):
    x: float
    y: float
    z: float


class Gesture(str, Enum):
    OPEN_PALM = "OPEN_PALM"
    FIST = "FIST"
    ONE_FINGER = "ONE_FINGER"
    TWO_FINGERS = "TWO_FINGERS"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Point:
    x: float
    y: float
    z: float = 0.0


# MediaPipe landmark indices. Each group is (MCP, PIP, DIP, TIP).
FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))


def _point(landmark: LandmarkLike) -> Point:
    return Point(float(landmark.x), float(landmark.y), float(getattr(landmark, "z", 0.0)))


def _distance(a: Point, b: Point) -> float:
    return sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def _joint_angle(a: Point, joint: Point, b: Point) -> float:
    """Return the angle at ``joint`` in degrees (180 means a straight finger)."""
    first = (a.x - joint.x, a.y - joint.y, a.z - joint.z)
    second = (b.x - joint.x, b.y - joint.y, b.z - joint.z)
    first_length = sqrt(sum(component * component for component in first))
    second_length = sqrt(sum(component * component for component in second))
    if first_length < 1e-6 or second_length < 1e-6:
        return 0.0
    cosine = sum(a_component * b_component for a_component, b_component in zip(first, second))
    cosine /= first_length * second_length
    return acos(max(-1.0, min(1.0, cosine))) * 180.0 / 3.141592653589793


def classify_gesture(landmarks: Sequence[LandmarkLike]) -> Gesture:
    """Classify one hand as OPEN_PALM, FIST, ONE_FINGER, TWO_FINGERS, or UNKNOWN.

    The rules use joint angles and distances normalized by palm size, rather than
    screen coordinates. A non-thumb finger is *extended* when its PIP joint is
    near straight and its tip lies substantially farther from the wrist than the
    PIP. It is *curled* when its PIP joint bends and its tip remains near the
    wrist. This makes the result independent of left/right handedness and mostly
    independent of camera distance. The thumb is intentionally not required:
    its apparent angle varies markedly with camera view and hand rotation.
    """
    if len(landmarks) != 21:
        return Gesture.UNKNOWN

    points = [_point(item) for item in landmarks]
    wrist = points[0]
    palm_scale = _distance(wrist, points[9])  # wrist -> middle MCP
    if palm_scale < 1e-4:
        return Gesture.UNKNOWN

    extended_fingers: list[int] = []
    curled_fingers: list[int] = []
    for finger_number, (mcp_index, pip_index, _dip_index, tip_index) in enumerate(FINGERS):
        mcp, pip, tip = points[mcp_index], points[pip_index], points[tip_index]
        angle = _joint_angle(mcp, pip, tip)
        tip_from_wrist = _distance(tip, wrist) / palm_scale
        pip_from_wrist = _distance(pip, wrist) / palm_scale
        if angle >= 150.0 and tip_from_wrist >= pip_from_wrist + 0.35:
            extended_fingers.append(finger_number)
        elif angle <= 125.0 and tip_from_wrist <= pip_from_wrist + 0.60:
            curled_fingers.append(finger_number)

    if len(extended_fingers) == 4:
        return Gesture.OPEN_PALM
    if len(curled_fingers) == 4:
        return Gesture.FIST
    # Finger 0 is the index finger; only accept unambiguous index and V poses.
    if extended_fingers == [0] and len(curled_fingers) == 3:
        return Gesture.ONE_FINGER
    if extended_fingers == [0, 1] and len(curled_fingers) == 2:
        return Gesture.TWO_FINGERS
    return Gesture.UNKNOWN

