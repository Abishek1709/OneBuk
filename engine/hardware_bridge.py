import os
import random

class HardwareBridge:
    """Provides a unified API for Real (RPi) and Virtual hardware."""
    
    def __init__(self):
        self.is_rpi = self._detect_rpi()
        self.mode = "PHYSICAL" if self.is_rpi else "VIRTUAL"
        self.virtual_connection_state = True # Default for easy testing
        
        if self.is_rpi:
            try:
                import RPi.GPIO as GPIO
                self.GPIO = GPIO
                self.GPIO.setmode(GPIO.BCM)
                self.GPIO.setwarnings(False)
            except ImportError:
                print("⚠️ GPIO Library missing on potential RPi. Falling back to VIRTUAL.")
                self.mode = "VIRTUAL"

    def _detect_rpi(self):
        """Detects if the code is running on a Raspberry Pi."""
        try:
            with open('/proc/cpuinfo', 'r') as f:
                for line in f:
                    if 'Hardware' in line:
                        if 'BCM' in line:
                            return True
            return False
        except:
            return False

    def validate_continuity(self, pin_source: int, pin_detector: int) -> bool:
        """Checks if there is a physical path between two pins."""
        if self.mode == "PHYSICAL":
            try:
                self.GPIO.setup(pin_source, self.GPIO.OUT)
                self.GPIO.setup(pin_detector, self.GPIO.IN, pull_up_down=self.GPIO.PUD_DOWN)
                
                # Pulse the source pin
                self.GPIO.output(pin_source, self.GPIO.HIGH)
                is_closed = self.GPIO.input(pin_detector) == self.GPIO.HIGH
                self.GPIO.output(pin_source, self.GPIO.LOW)
                
                return is_closed
            except Exception as e:
                print(f"❌ GPIO Error: {e}")
                return False
        else:
            # VIRTUAL MODE: Uses the manual override state
            print(f"🌐 [VIRTUAL HW] Checking continuity PIN {pin_source} -> {pin_detector}... STATE: {self.virtual_connection_state}")
            return self.virtual_connection_state

    def toggle_virtual_state(self, state: bool):
        """Sets the virtual connection state for testing purposes."""
        self.virtual_connection_state = state

    def get_raw_status(self):
        """Returns the current logic levels of Pin 17 and Pin 27 for the Observer."""
        if self.mode == "PHYSICAL":
            try:
                self.GPIO.setup(17, self.GPIO.IN)
                self.GPIO.setup(27, self.GPIO.IN)
                return {
                    "pin17": self.GPIO.input(17) == self.GPIO.HIGH,
                    "pin27": self.GPIO.input(27) == self.GPIO.HIGH,
                    "is_rpi": True
                }
            except:
                return {"pin17": False, "pin27": False, "is_rpi": False}
        else:
            return {
                "pin17": self.virtual_connection_state,
                "pin27": self.virtual_connection_state,
                "is_rpi": False
            }

# Global Instance
bridge = HardwareBridge()
