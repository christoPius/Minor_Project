from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from gesture_classifier import Gesture, Point, classify_gesture


def _base_hand() -> list[Point]:
    return [Point(0.0, 0.0) for _ in range(21)]


def _hand_with_fingers(curled: bool) -> list[Point]:
    """Synthetic hand with a wrist-to-middle-MCP palm scale of one."""
    points = _base_hand()
    points[0] = Point(0, 0)
    for number, (mcp, pip, dip, tip) in enumerate(((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))):
        x = -0.45 + number * 0.30
        points[mcp] = Point(x, 1.0)
        if curled:
            points[pip], points[dip], points[tip] = Point(x, 1.4), Point(x + 0.35, 1.4), Point(x + 0.05, 1.15)
        else:
            points[pip], points[dip], points[tip] = Point(x, 1.5), Point(x, 2.0), Point(x, 2.5)
    return points


def _hand_with_extended_fingers(extended_fingers: set[int]) -> list[Point]:
    points = _hand_with_fingers(curled=True)
    for number, (_mcp, pip, dip, tip) in enumerate(((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))):
        if number in extended_fingers:
            x = -0.45 + number * 0.30
            points[pip], points[dip], points[tip] = Point(x, 1.5), Point(x, 2.0), Point(x, 2.5)
    return points


def test_open_palm() -> None:
    assert classify_gesture(_hand_with_fingers(curled=False)) is Gesture.OPEN_PALM


def test_fist() -> None:
    assert classify_gesture(_hand_with_fingers(curled=True)) is Gesture.FIST


def test_one_finger_and_two_fingers() -> None:
    assert classify_gesture(_hand_with_extended_fingers({0})) is Gesture.ONE_FINGER
    assert classify_gesture(_hand_with_extended_fingers({0, 1})) is Gesture.TWO_FINGERS


def test_unknown_for_incomplete_or_mixed_hand() -> None:
    assert classify_gesture([]) is Gesture.UNKNOWN
    mixed = _hand_with_fingers(curled=False)
    mixed[8] = Point(-0.4, 1.2)
    assert classify_gesture(mixed) is Gesture.UNKNOWN

