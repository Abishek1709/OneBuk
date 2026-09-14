"""
OneBuk Mission Control — Raspberry Pi 4 SSH Telemetry Poller
=============================================================
Polls the Pi over SSH for temperature, RAM, CPU, throttle status.
All calls use 10-second timeouts. Results are cached in memory.
If the Pi is unreachable, status is set to OFFLINE gracefully.
"""

import asyncio
import time
import re
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from pathlib import Path

logger = logging.getLogger("pi_telemetry")

# SSH configuration
SSH_KEY_PATH = r"C:\Users\91861\.ssh\id_ed25519"
PI_HOST = "onebuk@192.168.29.90"
SSH_TIMEOUT = 10  # seconds
POLL_INTERVAL = 15  # seconds

SSH_BASE_ARGS = [
    "ssh",
    "-i", SSH_KEY_PATH,
    "-o", "ConnectTimeout=10",
    "-o", "BatchMode=yes",
    "-o", "StrictHostKeyChecking=no",
    PI_HOST,
]


@dataclass
class PiTelemetry:
    """Cached Pi telemetry state."""
    status: str = "UNKNOWN"         # ONLINE | OFFLINE | UNKNOWN
    temperature_c: Optional[float] = None
    ram_used_mb: Optional[float] = None
    ram_total_mb: Optional[float] = None
    ram_percent: Optional[float] = None
    cpu_percent: Optional[float] = None
    throttled_hex: Optional[str] = None
    throttled_desc: str = ""
    uptime_seconds: Optional[float] = None
    uptime_human: str = ""
    latency_ms: Optional[float] = None
    last_updated: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# Global cached state
_cached_telemetry = PiTelemetry()
_prev_cpu_idle: Optional[float] = None
_prev_cpu_total: Optional[float] = None
_poller_task: Optional[asyncio.Task] = None


async def _ssh_exec(command: str) -> Optional[str]:
    """Execute a single command on the Pi over SSH with timeout.
    Returns stdout string or None on failure."""
    try:
        proc = await asyncio.create_subprocess_exec(
            *SSH_BASE_ARGS, command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=SSH_TIMEOUT
        )
        if proc.returncode == 0:
            return stdout.decode("utf-8", errors="replace").strip()
        else:
            logger.warning(f"SSH command failed (rc={proc.returncode}): {command} -> {stderr.decode('utf-8', errors='replace').strip()}")
            return None
    except asyncio.TimeoutError:
        logger.warning(f"SSH command timed out: {command}")
        try:
            proc.kill()
        except Exception:
            pass
        return None
    except Exception as e:
        logger.warning(f"SSH exec error: {e}")
        return None


async def _ssh_exec_multi(commands: str) -> Optional[str]:
    """Execute multiple commands in a single SSH session (semicolon-separated)."""
    return await _ssh_exec(commands)


def _parse_meminfo(raw: str) -> tuple:
    """Parse /proc/meminfo output. Returns (total_mb, available_mb)."""
    total = available = 0
    for line in raw.splitlines():
        if line.startswith("MemTotal:"):
            total = int(re.search(r"(\d+)", line).group(1)) / 1024
        elif line.startswith("MemAvailable:"):
            available = int(re.search(r"(\d+)", line).group(1)) / 1024
    return round(total, 1), round(total - available, 1)


def _parse_cpu_stat(raw: str) -> tuple:
    """Parse first line of /proc/stat. Returns (idle, total)."""
    # cpu  user nice system idle iowait irq softirq steal guest guest_nice
    parts = raw.split()
    if len(parts) < 5:
        return 0, 0
    values = [int(x) for x in parts[1:]]  # skip 'cpu' label
    idle = values[3]
    total = sum(values)
    return idle, total


def _parse_throttle(hex_str: str) -> str:
    """Convert throttle hex to human-readable description."""
    if hex_str is None:
        return ""
    try:
        val = int(hex_str, 16)
    except (ValueError, TypeError):
        return hex_str
    if val == 0:
        return "No throttling"
    flags = []
    if val & 0x1:
        flags.append("Under-voltage detected")
    if val & 0x2:
        flags.append("ARM frequency capped")
    if val & 0x4:
        flags.append("Currently throttled")
    if val & 0x8:
        flags.append("Soft temperature limit active")
    if val & 0x10000:
        flags.append("Under-voltage has occurred")
    if val & 0x20000:
        flags.append("ARM frequency capping has occurred")
    if val & 0x40000:
        flags.append("Throttling has occurred")
    if val & 0x80000:
        flags.append("Soft temperature limit has occurred")
    return "; ".join(flags) if flags else f"Unknown (0x{val:x})"


def _format_uptime(seconds: float) -> str:
    """Format uptime seconds into human-readable string."""
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    mins = int((seconds % 3600) // 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    parts.append(f"{mins}m")
    return " ".join(parts)


async def poll_once() -> PiTelemetry:
    """Perform one telemetry poll cycle. Updates and returns cached state."""
    global _cached_telemetry, _prev_cpu_idle, _prev_cpu_total

    start = time.monotonic()

    # Single SSH session with multiple commands for efficiency
    combined_cmd = (
        "cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null; "
        "echo '---SEPARATOR---'; "
        "cat /proc/meminfo 2>/dev/null; "
        "echo '---SEPARATOR---'; "
        "head -1 /proc/stat 2>/dev/null; "
        "echo '---SEPARATOR---'; "
        "cat /proc/uptime 2>/dev/null; "
        "echo '---SEPARATOR---'; "
        "vcgencmd get_throttled 2>/dev/null || echo 'N/A'"
    )

    result = await _ssh_exec_multi(combined_cmd)
    elapsed_ms = round((time.monotonic() - start) * 1000, 1)

    if result is None:
        _cached_telemetry = PiTelemetry(
            status="OFFLINE",
            latency_ms=elapsed_ms,
            last_updated=time.strftime("%Y-%m-%dT%H:%M:%S"),
            error="SSH connection failed or timed out",
        )
        return _cached_telemetry

    # Parse sections
    sections = result.split("---SEPARATOR---")
    telemetry = PiTelemetry(status="ONLINE", latency_ms=elapsed_ms)
    telemetry.last_updated = time.strftime("%Y-%m-%dT%H:%M:%S")

    # Temperature (millidegrees -> degrees)
    if len(sections) > 0:
        try:
            raw_temp = sections[0].strip()
            telemetry.temperature_c = round(int(raw_temp) / 1000.0, 1)
        except (ValueError, IndexError):
            pass

    # Memory
    if len(sections) > 1:
        try:
            total_mb, used_mb = _parse_meminfo(sections[1].strip())
            telemetry.ram_total_mb = total_mb
            telemetry.ram_used_mb = used_mb
            if total_mb > 0:
                telemetry.ram_percent = round((used_mb / total_mb) * 100, 1)
        except Exception:
            pass

    # CPU
    if len(sections) > 2:
        try:
            idle, total = _parse_cpu_stat(sections[2].strip())
            if _prev_cpu_idle is not None and _prev_cpu_total is not None:
                d_idle = idle - _prev_cpu_idle
                d_total = total - _prev_cpu_total
                if d_total > 0:
                    telemetry.cpu_percent = round((1.0 - d_idle / d_total) * 100, 1)
            _prev_cpu_idle = idle
            _prev_cpu_total = total
        except Exception:
            pass

    # Uptime
    if len(sections) > 3:
        try:
            uptime_str = sections[3].strip().split()[0]
            telemetry.uptime_seconds = float(uptime_str)
            telemetry.uptime_human = _format_uptime(telemetry.uptime_seconds)
        except (ValueError, IndexError):
            pass

    # Throttle
    if len(sections) > 4:
        raw_throttle = sections[4].strip()
        if "N/A" not in raw_throttle:
            # Format: throttled=0x0
            match = re.search(r"0x[0-9a-fA-F]+", raw_throttle)
            if match:
                telemetry.throttled_hex = match.group(0)
                telemetry.throttled_desc = _parse_throttle(telemetry.throttled_hex)

    _cached_telemetry = telemetry
    return telemetry


def get_cached_telemetry() -> Dict[str, Any]:
    """Return the most recent cached telemetry as a dict."""
    return _cached_telemetry.to_dict()


def get_cached_status() -> Dict[str, Any]:
    """Return a minimal status dict (status + latency)."""
    return {
        "status": _cached_telemetry.status,
        "latency_ms": _cached_telemetry.latency_ms,
        "last_updated": _cached_telemetry.last_updated,
    }


async def _poller_loop():
    """Background polling loop."""
    logger.info(f"Pi telemetry poller started (interval={POLL_INTERVAL}s)")
    while True:
        try:
            await poll_once()
            logger.debug(f"Telemetry: status={_cached_telemetry.status}, temp={_cached_telemetry.temperature_c}°C")
        except Exception as e:
            logger.error(f"Poller error: {e}")
        await asyncio.sleep(POLL_INTERVAL)


def start_poller():
    """Start the background telemetry poller as an asyncio task."""
    global _poller_task
    if _poller_task is None or _poller_task.done():
        _poller_task = asyncio.create_task(_poller_loop())
        logger.info("Pi telemetry background poller launched")
    return _poller_task


def stop_poller():
    """Stop the background telemetry poller."""
    global _poller_task
    if _poller_task and not _poller_task.done():
        _poller_task.cancel()
        logger.info("Pi telemetry poller stopped")
    _poller_task = None
