"""Small stateful helpers shared by the desktop application."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Deque, Optional

from gesture_classifier import Gesture


class StabilizationStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    UNSTABLE = "UNSTABLE"
    DUPLICATE = "DUPLICATE"
    IGNORED_UNKNOWN = "IGNORED_UNKNOWN"


@dataclass(frozen=True)
class StabilizationResult:
    """Result of considering one raw gesture prediction."""

    status: StabilizationStatus
    accepted_gesture: Optional[Gesture] = None


class GestureStabilizer:
    """Accept a gesture only after a configurable consecutive-frame history."""

    def __init__(self, stable_frames: int) -> None:
        if stable_frames < 1:
            raise ValueError("stable_frames must be at least 1")
        self._history: Deque[Gesture] = deque(maxlen=stable_frames)
        self._accepted: Optional[Gesture] = None

    def process(self, gesture: Gesture) -> StabilizationResult:
        """Process a raw prediction and describe why it was or was not accepted.

        UNKNOWN clears the history. Repeating an already accepted gesture does
        not produce another result, which prevents repeated command execution.
        """
        if gesture is Gesture.UNKNOWN:
            self._history.clear()
            return StabilizationResult(StabilizationStatus.IGNORED_UNKNOWN)
        self._history.append(gesture)
        if len(self._history) < self._history.maxlen or len(set(self._history)) != 1:
            return StabilizationResult(StabilizationStatus.UNSTABLE)
        stable = self._history[0]
        if stable == self._accepted:
            return StabilizationResult(StabilizationStatus.DUPLICATE)
        self._accepted = stable
        return StabilizationResult(StabilizationStatus.ACCEPTED, stable)

    def update(self, gesture: Gesture) -> Optional[Gesture]:
        """Compatibility helper returning only a newly accepted gesture."""
        return self.process(gesture).accepted_gesture

