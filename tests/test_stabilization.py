from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from gesture_classifier import Gesture
from utils import GestureStabilizer, StabilizationStatus


def test_accepts_only_consecutive_predictions() -> None:
    stabilizer = GestureStabilizer(3)
    assert stabilizer.process(Gesture.OPEN_PALM).status is StabilizationStatus.UNSTABLE
    assert stabilizer.process(Gesture.FIST).status is StabilizationStatus.UNSTABLE
    assert stabilizer.process(Gesture.OPEN_PALM).status is StabilizationStatus.UNSTABLE
    assert stabilizer.process(Gesture.OPEN_PALM).status is StabilizationStatus.UNSTABLE
    accepted = stabilizer.process(Gesture.OPEN_PALM)
    assert accepted.status is StabilizationStatus.ACCEPTED
    assert accepted.accepted_gesture is Gesture.OPEN_PALM


def test_unknown_and_temporary_no_hand_clear_the_history() -> None:
    stabilizer = GestureStabilizer(2)
    stabilizer.process(Gesture.ONE_FINGER)
    assert stabilizer.process(Gesture.UNKNOWN).status is StabilizationStatus.IGNORED_UNKNOWN
    assert stabilizer.process(Gesture.ONE_FINGER).status is StabilizationStatus.UNSTABLE
    assert stabilizer.process(Gesture.ONE_FINGER).accepted_gesture is Gesture.ONE_FINGER


def test_held_gesture_is_not_reaccepted() -> None:
    stabilizer = GestureStabilizer(2)
    stabilizer.process(Gesture.FIST)
    assert stabilizer.process(Gesture.FIST).status is StabilizationStatus.ACCEPTED
    assert stabilizer.process(Gesture.FIST).status is StabilizationStatus.DUPLICATE
