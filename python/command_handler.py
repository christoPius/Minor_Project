"""Local, hardware-independent device command handling for the dashboard."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import time
from typing import Callable, Optional

from gesture_classifier import Gesture


class DeviceState(str, Enum):
    ON = "ON"
    OFF = "OFF"
    UNKNOWN = "UNKNOWN"


class CommandStatus(str, Enum):
    EXECUTED = "EXECUTED"
    IGNORED = "IGNORED"
    COOLDOWN = "COOLDOWN"


@dataclass(frozen=True)
class CommandResult:
    status: CommandStatus
    message: str
    target_device: Optional[int] = None
    action: Optional[str] = None
    simulated: bool = True


class DeviceCommandHandler:
    """Single source of truth for two simulated device states.

    The handler deliberately models *local simulation only*. A future ESP32
    adapter can consume the same commands, but this class never claims that
    physical hardware changed state.
    """

    def __init__(self, cooldown_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        if cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must not be negative")
        self.cooldown_seconds = cooldown_seconds
        self._clock = clock
        self._states = {1: DeviceState.OFF, 2: DeviceState.OFF}
        self.selected_device = 1
        self._last_command_at: dict[tuple[int, str], float] = {}

    @property
    def states(self) -> dict[int, DeviceState]:
        return dict(self._states)

    def handle_gesture(self, gesture: Gesture) -> CommandResult:
        """Interpret an already stabilized gesture without using hardware."""
        if gesture is Gesture.UNKNOWN:
            return CommandResult(CommandStatus.IGNORED, "Unknown gesture ignored")
        if gesture is Gesture.ONE_FINGER:
            self.selected_device = 1
            return CommandResult(CommandStatus.EXECUTED, "Device 1 selected", target_device=1, action="SELECT")
        if gesture is Gesture.TWO_FINGERS:
            self.selected_device = 2
            return CommandResult(CommandStatus.EXECUTED, "Device 2 selected", target_device=2, action="SELECT")
        if gesture is Gesture.OPEN_PALM:
            return self.set_device(self.selected_device, DeviceState.ON, source="gesture")
        if gesture is Gesture.FIST:
            return self.set_device(self.selected_device, DeviceState.OFF, source="gesture")
        return CommandResult(CommandStatus.IGNORED, "Gesture ignored")

    def set_device(self, device_id: int, state: DeviceState, source: str = "manual") -> CommandResult:
        """Set one simulated device state, applying cooldown to gesture commands."""
        if device_id not in self._states:
            raise ValueError("device_id must be 1 or 2")
        if state not in (DeviceState.ON, DeviceState.OFF):
            raise ValueError("state must be ON or OFF")
        action = state.value
        now = self._clock()
        key = (device_id, action)
        if source == "gesture" and now - self._last_command_at.get(key, float("-inf")) < self.cooldown_seconds:
            return CommandResult(CommandStatus.COOLDOWN, f"Device {device_id} {action} ignored during cooldown", device_id, action)
        self._states[device_id] = state
        self._last_command_at[key] = now
        return CommandResult(CommandStatus.EXECUTED, f"Device {device_id} simulated {action}", device_id, action)
