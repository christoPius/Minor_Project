from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from command_handler import CommandStatus, DeviceCommandHandler, DeviceState
from gesture_classifier import Gesture


def test_gesture_mapping_and_independent_simulated_states() -> None:
    handler = DeviceCommandHandler(0, clock=lambda: 1.0)
    assert handler.handle_gesture(Gesture.TWO_FINGERS).target_device == 2
    assert handler.handle_gesture(Gesture.OPEN_PALM).status is CommandStatus.EXECUTED
    assert handler.states == {1: DeviceState.OFF, 2: DeviceState.ON}
    handler.handle_gesture(Gesture.ONE_FINGER)
    handler.handle_gesture(Gesture.FIST)
    assert handler.states == {1: DeviceState.OFF, 2: DeviceState.ON}


def test_manual_controls_update_only_the_target_device() -> None:
    handler = DeviceCommandHandler(1.5)
    handler.set_device(1, DeviceState.ON)
    handler.set_device(2, DeviceState.OFF)
    assert handler.states[1] is DeviceState.ON
    assert handler.states[2] is DeviceState.OFF


def test_unknown_gesture_never_triggers_a_command() -> None:
    handler = DeviceCommandHandler(0)
    result = handler.handle_gesture(Gesture.UNKNOWN)
    assert result.status is CommandStatus.IGNORED
    assert handler.states == {1: DeviceState.OFF, 2: DeviceState.OFF}


def test_gesture_command_cooldown_prevents_repeated_actions() -> None:
    now = [10.0]
    handler = DeviceCommandHandler(2.0, clock=lambda: now[0])
    assert handler.handle_gesture(Gesture.OPEN_PALM).status is CommandStatus.EXECUTED
    assert handler.handle_gesture(Gesture.OPEN_PALM).status is CommandStatus.COOLDOWN
    now[0] += 2.1
    assert handler.handle_gesture(Gesture.OPEN_PALM).status is CommandStatus.EXECUTED
