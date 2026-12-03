from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import Mock

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from esp32_client import ESP32Client


def _response(payload: object) -> Mock:
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = payload
    return response


def test_on_off_and_status_use_expected_endpoints() -> None:
    session = Mock()
    session.get.side_effect = [_response({"status": "success", "device": "ON"}), _response({"status": "success", "device": "OFF"}), _response({"device": "OFF"})]
    client = ESP32Client("192.168.1.50", port=8080, timeout=1.5, session=session)
    assert client.turn_on()["device"] == "ON"
    assert client.turn_off()["device"] == "OFF"
    assert client.get_status()["device"] == "OFF"
    assert [call.args[0] for call in session.get.call_args_list] == [
        "http://192.168.1.50:8080/on", "http://192.168.1.50:8080/off", "http://192.168.1.50:8080/status"
    ]


def test_timeout_and_connection_failure_are_safe() -> None:
    session = Mock()
    session.get.side_effect = requests.Timeout("slow")
    client = ESP32Client("host", session=session)
    assert client.turn_on() is None
    assert client.connected is False
    session.get.side_effect = requests.ConnectionError("down")
    assert client.get_status() is None


def test_invalid_json_response_is_safe() -> None:
    session = Mock()
    session.get.return_value = _response(["not", "an", "object"])
    client = ESP32Client("host", session=session)
    assert client.turn_off() is None
    assert client.connected is False


def test_device_specific_endpoints() -> None:
    session = Mock()
    session.get.side_effect = [_response({"device1": "ON", "device2": "OFF"}), _response({"device1": "ON", "device2": "OFF"})]
    client = ESP32Client("host", session=session)
    assert client.turn_device_on(1)["device1"] == "ON"
    assert client.turn_device_off(2)["device2"] == "OFF"
    assert [call.args[0] for call in session.get.call_args_list] == [
        "http://host:80/device/1/on", "http://host:80/device/2/off"
    ]

