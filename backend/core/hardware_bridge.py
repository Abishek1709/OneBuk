"""
OneBuk / IAECLS — Hardware Bridge & Ambient Observer (Slice 3)
==============================================================
Provides a unified hardware abstraction for Raspberry Pi 4 GPIO (pins 17/27)
with a deterministic Virtual Hardware fallback for desktop testing.
Monitors physical circuit continuity and emits real-time hardware telemetry.
"""

import os
import sys
import asyncio
from typing import Dict, Any, Optional, Callable


class HardwareBridge:
    """
    Unified interface for physical RPi GPIO continuity checking
    and virtual hardware simulation.
    """

    def __init__(self, force_mode: Optional[str] = None):
        self.is_rpi = self._detect_rpi() if force_mode is None else (force_mode.upper() == "PHYSICAL")
        self.mode = "PHYSICAL" if self.is_rpi else "VIRTUAL"
        self.virtual_connection_state = False # Default disconnected until student builds circuit
        self.virtual_override = False # When True, uses virtual state even if on physical Pi
        self.GPIO = None

        if self.mode == "PHYSICAL":
            try:
                import RPi.GPIO as GPIO
                self.GPIO = GPIO
                self.GPIO.setmode(GPIO.BCM)
                self.GPIO.setwarnings(False)
            except Exception as e:
                # Graceful degradation to virtual mode if library fails
                self.mode = "VIRTUAL"
                self.is_rpi = False

    def _detect_rpi(self) -> bool:
        """Detects if code is executing on Raspberry Pi hardware."""
        if os.environ.get("ONEBUK_HARDWARE_MODE", "").upper() == "PHYSICAL":
            return True
        try:
            if os.path.exists("/proc/cpuinfo"):
                with open("/proc/cpuinfo", "r") as f:
                    for line in f:
                        if "Hardware" in line or "Model" in line:
                            if "BCM" in line or "Raspberry Pi" in line:
                                return True
            return False
        except Exception:
            return False

    def validate_continuity(self, pin_source: int = 17, pin_detector: int = 27) -> bool:
        """
        Tests physical continuity between a pulse source pin and a detector pin.
        Returns True if the circuit path is closed, False if open.
        """
        if self.virtual_override or self.mode != "PHYSICAL" or not self.GPIO:
            return self.virtual_connection_state

        try:
            self.GPIO.setup(pin_source, self.GPIO.OUT)
            self.GPIO.setup(pin_detector, self.GPIO.IN, pull_up_down=self.GPIO.PUD_DOWN)

            # Pulse source pin HIGH
            self.GPIO.output(pin_source, self.GPIO.HIGH)
            is_closed = bool(self.GPIO.input(pin_detector) == self.GPIO.HIGH)
            self.GPIO.output(pin_source, self.GPIO.LOW)
            return is_closed
        except Exception:
            return False

    def toggle_virtual_state(self, state: bool) -> bool:
        """Sets the virtual continuity state for testing or UI simulation."""
        self.virtual_connection_state = state
        self.virtual_override = True
        return self.virtual_connection_state

    def reset_hardware(self):
        """Resets virtual override to read raw physical hardware."""
        self.virtual_override = False
        self.virtual_connection_state = False

    def get_raw_status(self) -> Dict[str, Any]:
        """Returns the current logic levels of Pin 17 and Pin 27."""
        if self.virtual_override:
            return {
                "mode": self.mode,
                "is_rpi": (self.mode == "PHYSICAL"),
                "pin17": self.virtual_connection_state,
                "pin27": self.virtual_connection_state,
                "continuity": self.virtual_connection_state,
                "virtual_override": True
            }

        if self.mode == "PHYSICAL" and self.GPIO:
            try:
                self.GPIO.setup(17, self.GPIO.IN)
                self.GPIO.setup(27, self.GPIO.IN)
                p17 = bool(self.GPIO.input(17) == self.GPIO.HIGH)
                p27 = bool(self.GPIO.input(27) == self.GPIO.HIGH)
                return {
                    "mode": "PHYSICAL",
                    "is_rpi": True,
                    "pin17": p17,
                    "pin27": p27,
                    "continuity": self.validate_continuity(17, 27)
                }
            except Exception:
                pass

        return {
            "mode": "VIRTUAL",
            "is_rpi": False,
            "pin17": self.virtual_connection_state,
            "pin27": self.virtual_connection_state,
            "continuity": self.virtual_connection_state
        }


class AmbientObserver:
    """
    Background worker monitoring GPIO continuity changes
    and triggering callbacks upon physical circuit state changes.
    """

    def __init__(self, bridge: HardwareBridge, poll_interval: float = 1.0):
        self.bridge = bridge
        self.poll_interval = poll_interval
        self.is_running = False
        self.last_state: Optional[bool] = None
        self.listeners = []

    def add_listener(self, callback: Callable[[bool], None]):
        self.listeners.append(callback)

    async def start(self):
        """Runs the ambient polling loop asynchronously."""
        self.is_running = True
        self.last_state = self.bridge.validate_continuity()

        while self.is_running:
            try:
                current_state = self.bridge.validate_continuity()
                if current_state != self.last_state:
                    self.last_state = current_state
                    for listener in self.listeners:
                        try:
                            if asyncio.iscoroutinefunction(listener):
                                await listener(current_state)
                            else:
                                listener(current_state)
                        except Exception:
                            pass
                await asyncio.sleep(self.poll_interval)
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(self.poll_interval)

    def stop(self):
        self.is_running = False


# Default singleton bridge
default_bridge = HardwareBridge()
