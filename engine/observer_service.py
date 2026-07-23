import threading
import time
from datetime import datetime
from engine.hardware_bridge import bridge

class AmbientObserver(threading.Thread):
    """The AI's 'Eyes and Ears' - Polling hardware and sim state in the background."""
    
    def __init__(self):
        super().__init__()
        self.daemon = True # Kill with main process
        self.running = True
        self.last_state = {"pin17": False, "pin27": False}
        self.latest_events = []
        self._lock = threading.Lock()

    def run(self):
        print("[OBSERVER] Project Genesis: Ambient Observer Service Online.")
        while self.running:
            try:
                # 1. Poll Hardware
                current_hw = bridge.get_raw_status() # Assuming bridge has this or we use simulated values
                
                # Simple logic for now: Detect changes
                with self._lock:
                    if current_hw.get("pin17") != self.last_state["pin17"]:
                        self.latest_events.append({
                            "type": "PHYSICAL_CHANGE",
                            "msg": f"Pin 17 resonance shifted to {current_hw.get('pin17')}",
                            "time": datetime.now().isoformat()
                        })
                        self.last_state["pin17"] = current_hw.get("pin17")
                
                # 2. Update Global Intelligence state
                # In a more complex system, this would push to a Queue
                
                time.sleep(2) # Poll every 2 seconds to avoid CPU spike
            except Exception as e:
                print(f"⚠️ Observer Error: {e}")
                time.sleep(5)

    def get_events(self, clear=True):
        """AI Core calls this to see what 'senses' it has experienced."""
        with self._lock:
            events = list(self.latest_events)
            if clear:
                self.latest_events = []
            return events

# Singleton Instance
observer = AmbientObserver()
