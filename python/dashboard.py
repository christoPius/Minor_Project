"""PySide6 desktop dashboard for local gesture-control simulation."""
from __future__ import annotations

from datetime import datetime
import logging
from typing import Callable, Optional

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QCloseEvent, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

import config
from camera_worker import CameraWorker
from command_handler import CommandResult, CommandStatus, DeviceCommandHandler, DeviceState
from gesture_classifier import Gesture
from utils import GestureStabilizer, StabilizationResult, StabilizationStatus


APP_STYLESHEET = """
QMainWindow { background: #101827; color: #e5e7eb; }
QFrame#panel, QFrame#card { background: #1f2937; border: 1px solid #374151; border-radius: 10px; }
QLabel#title { font-size: 24px; font-weight: 700; color: #f9fafb; }
QLabel#subtitle { color: #9ca3af; }
QLabel#stateOn { color: #34d399; font-weight: 700; }
QLabel#stateOff { color: #f87171; font-weight: 700; }
QLabel#stateUnknown { color: #fbbf24; font-weight: 700; }
QPushButton { background: #2563eb; color: white; padding: 8px 14px; border: 0; border-radius: 6px; font-weight: 600; }
QPushButton:hover { background: #3b82f6; }
QPushButton#offButton { background: #b91c1c; }
QPushButton#secondary { background: #374151; }
QListWidget { background: #111827; border: 1px solid #374151; border-radius: 6px; color: #d1d5db; }
"""


class DeviceCard(QFrame):
    """Independent simulated-state card with manual controls."""

    def __init__(self, device_id: int, command_handler: DeviceCommandHandler, on_result: Callable[[CommandResult], None]) -> None:
        super().__init__()
        self.device_id = device_id
        self._handler = command_handler
        self._on_result = on_result
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.addWidget(QLabel(f"Device {device_id}"))
        self.state_label = QLabel()
        layout.addWidget(self.state_label)
        layout.addWidget(QLabel("Gesture: select device, then palm / fist"))
        controls = QHBoxLayout()
        on_button = QPushButton("Manual ON")
        off_button = QPushButton("Manual OFF")
        off_button.setObjectName("offButton")
        on_button.clicked.connect(lambda: self._on_result(self._handler.set_device(device_id, DeviceState.ON)))
        off_button.clicked.connect(lambda: self._on_result(self._handler.set_device(device_id, DeviceState.OFF)))
        controls.addWidget(on_button)
        controls.addWidget(off_button)
        layout.addLayout(controls)
        self.update_state(DeviceState.OFF)

    def update_state(self, state: DeviceState) -> None:
        self.state_label.setText(f"State: {state.value} (LOCAL SIMULATION)")
        self.state_label.setObjectName("stateOn" if state is DeviceState.ON else "stateOff" if state is DeviceState.OFF else "stateUnknown")
        self.state_label.style().unpolish(self.state_label)
        self.state_label.style().polish(self.state_label)


class DashboardWindow(QMainWindow):
    """Coordinates the GUI, background camera worker, and local command layer."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(config.WINDOW_NAME)
        self.setMinimumSize(1120, 720)
        self._worker: Optional[CameraWorker] = None
        self._stabilizer = GestureStabilizer(config.GESTURE_STABLE_FRAMES)
        self._commands = DeviceCommandHandler(config.GESTURE_COMMAND_COOLDOWN_SECONDS)
        self._last_recognition_signature: Optional[tuple[str, StabilizationStatus]] = None
        self._build_ui()
        self._refresh_device_cards()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(20, 20, 20, 20)
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Gesture-Controlled Device")
        title.setObjectName("title")
        title_box.addWidget(title)
        subtitle = QLabel("Desktop dashboard — local simulation mode")
        subtitle.setObjectName("subtitle")
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        self.start_button = QPushButton("Start Camera")
        self.stop_button = QPushButton("Stop Camera")
        self.stop_button.setObjectName("secondary")
        self.stop_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_camera)
        self.stop_button.clicked.connect(self.stop_camera)
        header.addWidget(self.start_button)
        header.addWidget(self.stop_button)
        outer.addLayout(header)

        grid = QGridLayout()
        camera_panel = self._panel()
        camera_layout = QVBoxLayout(camera_panel)
        camera_layout.addWidget(QLabel("Live camera"))
        self.camera_label = QLabel("Camera stopped. Select Start Camera to begin.")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(580, 410)
        self.camera_label.setStyleSheet("background: #111827; border-radius: 6px; color: #9ca3af;")
        camera_layout.addWidget(self.camera_label)
        grid.addWidget(camera_panel, 0, 0, 2, 1)

        controls_panel = self._panel()
        controls_layout = QVBoxLayout(controls_panel)
        controls_layout.addWidget(QLabel("Devices — simulated locally"))
        self.cards = [DeviceCard(1, self._commands, self._handle_manual_result), DeviceCard(2, self._commands, self._handle_manual_result)]
        for card in self.cards:
            controls_layout.addWidget(card)
        grid.addWidget(controls_panel, 0, 1)

        status_panel = self._panel()
        status_layout = QVBoxLayout(status_panel)
        status_layout.addWidget(QLabel("Gesture status"))
        self.detected_label = QLabel("Detected: NONE")
        self.accepted_label = QLabel("Accepted: —")
        self.command_label = QLabel("Command: —")
        self.recognition_label = QLabel("Recognition: Waiting for camera")
        for label in (self.detected_label, self.accepted_label, self.command_label, self.recognition_label):
            status_layout.addWidget(label)
        status_layout.addWidget(QLabel("Connection status"))
        connection = QLabel("ESP32: NOT CONFIGURED — simulation mode only")
        connection.setObjectName("stateUnknown")
        status_layout.addWidget(connection)
        grid.addWidget(status_panel, 1, 1)
        outer.addLayout(grid, 1)

        history_panel = self._panel()
        history_layout = QVBoxLayout(history_panel)
        history_header = QHBoxLayout()
        history_header.addWidget(QLabel("Activity history"))
        history_header.addStretch()
        clear_button = QPushButton("Clear History")
        clear_button.setObjectName("secondary")
        clear_button.clicked.connect(self.clear_history)
        history_header.addWidget(clear_button)
        history_layout.addLayout(history_header)
        self.history = QListWidget()
        history_layout.addWidget(self.history)
        outer.addWidget(history_panel)

    @staticmethod
    def _panel() -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        return panel

    @Slot()
    def start_camera(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._worker = CameraWorker()
        self._worker.frame_ready.connect(self.show_frame)
        self._worker.prediction_ready.connect(self.process_prediction)
        self._worker.camera_error.connect(self.show_camera_error)
        self._worker.camera_started.connect(self._camera_started)
        self._worker.camera_stopped.connect(self._camera_stopped)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.camera_label.setText("Starting camera…")
        self._worker.start()

    @Slot()
    def stop_camera(self) -> None:
        if self._worker is not None:
            self._worker.stop()
            self.camera_label.setText("Stopping camera…")

    @Slot(QImage)
    def show_frame(self, image: QImage) -> None:
        pixmap = QPixmap.fromImage(image).scaled(self.camera_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.camera_label.setPixmap(pixmap)

    @Slot(object, bool)
    def process_prediction(self, gesture: Gesture, hand_detected: bool) -> None:
        shown = gesture.value if hand_detected else "NONE"
        self.detected_label.setText(f"Detected: {shown}")
        result = self._stabilizer.process(gesture)
        self.recognition_label.setText(f"Recognition: {self._recognition_message(result, hand_detected)}")
        signature = (shown, result.status)
        if signature != self._last_recognition_signature:
            logging.info("Gesture recognized: %s (%s)", shown, result.status.value)
            self._last_recognition_signature = signature
        if result.status is StabilizationStatus.ACCEPTED and result.accepted_gesture is not None:
            logging.info("Gesture accepted: %s", result.accepted_gesture.value)
            self.accepted_label.setText(f"Accepted: {result.accepted_gesture.value}")
            command = self._commands.handle_gesture(result.accepted_gesture)
            if command.status is not CommandStatus.EXECUTED:
                logging.info("Gesture command rejected: %s", command.message)
            self._record_result(result.accepted_gesture.value, command)
            self._refresh_device_cards()

    @staticmethod
    def _recognition_message(result: StabilizationResult, hand_detected: bool) -> str:
        if not hand_detected:
            return "No hand — ignored"
        return {
            StabilizationStatus.ACCEPTED: "Accepted after stabilization",
            StabilizationStatus.UNSTABLE: "Waiting for stable prediction",
            StabilizationStatus.DUPLICATE: "Held gesture ignored",
            StabilizationStatus.IGNORED_UNKNOWN: "Unknown gesture ignored",
        }[result.status]

    @Slot(str)
    def show_camera_error(self, message: str) -> None:
        logging.warning("Camera: %s", message)
        self.camera_label.setText(f"Camera error: {message}")
        self.recognition_label.setText("Recognition: Camera unavailable")
        self._add_history("Camera", "—", "ERROR", message)

    @Slot()
    def _camera_started(self) -> None:
        self._add_history("Camera", "—", "STARTED", "Camera and landmark detector started")

    @Slot()
    def _camera_stopped(self) -> None:
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        if self.camera_label.pixmap() is not None:
            self.camera_label.setText("Camera stopped.")
            self.camera_label.setPixmap(QPixmap())
        self._worker = None

    def _handle_manual_result(self, result: CommandResult) -> None:
        self._record_result("MANUAL", result)
        self._refresh_device_cards()

    def _record_result(self, gesture: str, result: CommandResult) -> None:
        target = f"Device {result.target_device}" if result.target_device else "—"
        self.command_label.setText(f"Command: {result.message}")
        self._add_history(gesture, target, result.status.value, result.message)

    def _add_history(self, gesture: str, target: str, outcome: str, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.history.insertItem(0, f"{timestamp} | {gesture} | {target} | {outcome} | {message} [LOCAL]")

    def _refresh_device_cards(self) -> None:
        states = self._commands.states
        for card in self.cards:
            card.update_state(states[card.device_id])

    @Slot()
    def clear_history(self) -> None:
        if QMessageBox.question(self, "Clear history", "Clear all activity history?") is QMessageBox.StandardButton.Yes:
            self.history.clear()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.stop_camera()
        if self._worker is not None:
            self._worker.wait(2500)
        event.accept()


def run_dashboard() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(APP_STYLESHEET)
    window = DashboardWindow()
    window.show()
    return app.exec()
