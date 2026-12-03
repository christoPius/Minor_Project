"""Resilient HTTP client for the ESP32 firmware endpoints."""
from __future__ import annotations

import logging
from typing import Any, Optional

import requests

LOGGER = logging.getLogger(__name__)


class ESP32Client:
    """Communicate with one ESP32 without allowing network failures to crash CV."""

    def __init__(self, host: str, port: int = 80, timeout: float = 2.0, session: Optional[requests.Session] = None) -> None:
        self.base_url = f"http://{host}:{port}"
        self.timeout = timeout
        self.session = session or requests.Session()
        self.connected = False

    def _get(self, path: str) -> Optional[dict[str, Any]]:
        try:
            response = self.session.get(f"{self.base_url}{path}", timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("response JSON is not an object")
            self.connected = True
            return payload
        except (requests.RequestException, ValueError) as exc:
            if self.connected:
                LOGGER.warning("ESP32 unavailable: %s", exc)
            else:
                LOGGER.debug("ESP32 unavailable: %s", exc)
            self.connected = False
            return None

    def turn_on(self) -> Optional[dict[str, Any]]:
        return self._get("/on")

    def turn_off(self) -> Optional[dict[str, Any]]:
        return self._get("/off")

    def turn_device_on(self, device_id: int) -> Optional[dict[str, Any]]:
        return self._get(f"/device/{device_id}/on")

    def turn_device_off(self, device_id: int) -> Optional[dict[str, Any]]:
        return self._get(f"/device/{device_id}/off")

    def get_status(self) -> Optional[dict[str, Any]]:
        return self._get("/status")

