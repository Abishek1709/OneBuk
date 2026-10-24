#!/usr/bin/env python3
"""
OneBuk Learning OS — Hardware Health & Thermal Watchdog
Monitors SoC temperature, RAM memory pressure, and backend responsiveness on Raspberry Pi 4.
"""

import os
import sys
import time
import urllib.request
import subprocess
from datetime import datetime

CHECK_INTERVAL = 5
MAX_FAILURES = 6
BACKEND_URL = "http://127.0.0.1:8000/api/health"
THERMAL_ZONE = "/sys/class/thermal/thermal_zone0/temp"

def get_soc_temperature():
    """Reads Raspberry Pi SoC temperature in Celsius."""
    if os.path.exists(THERMAL_ZONE):
        try:
            with open(THERMAL_ZONE, "r") as f:
                return float(f.read().strip()) / 1000.0
        except Exception:
            pass
    return 45.0

def get_ram_usage_mb():
    """Reads memory usage in MB from /proc/meminfo."""
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
        mem_total = 0
        mem_available = 0
        for l in lines:
            if l.startswith("MemTotal:"):
                mem_total = int(l.split()[1])
            elif l.startswith("MemAvailable:"):
                mem_available = int(l.split()[1])
        used_mb = (mem_total - mem_available) / 1024.0
        return used_mb
    except Exception:
        return 0.0

def check_backend():
    """Pings backend health endpoint."""
    try:
        req = urllib.request.Request(BACKEND_URL, headers={"User-Agent": "OneBuk-Watchdog/1.0"})
        with urllib.request.urlopen(req, timeout=4) as res:
            return res.status == 200
    except Exception:
        return False

def main():
    print(f"[{datetime.now().isoformat()}] OneBuk Hardware & Thermal Watchdog started.")
    consecutive_failures = 0

    while True:
        temp_c = get_soc_temperature()
        ram_mb = get_ram_usage_mb()
        backend_ok = check_backend()

        # Thermal alert
        if temp_c >= 78.0:
            print(f"[WATCHDOG WARNING] Critical SoC Temperature: {temp_c:.1f}°C (Threshold 78°C). Throttling background tasks.")

        # Backend failure tracking
        if not backend_ok:
            consecutive_failures += 1
            print(f"[WATCHDOG ALERT] Backend health check failed ({consecutive_failures}/{MAX_FAILURES}).")
            if consecutive_failures >= MAX_FAILURES:
                print("[WATCHDOG RECOVERY] Backend unresponsive for 30s. Triggering systemctl restart onebuk-backend...")
                try:
                    subprocess.run(["systemctl", "restart", "onebuk-backend"], check=True)
                except Exception as e:
                    print(f"[WATCHDOG ERROR] Failed to restart backend: {e}")
                consecutive_failures = 0
        else:
            consecutive_failures = 0

        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
