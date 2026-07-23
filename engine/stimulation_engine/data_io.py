"""
Stimulation Engine — Data I/O & Logging
───────────────────────────────────────
Centralized data management:
  • DataLogger — JSON-lines event logging for all modules
  • StreamManager — in-memory stream transport (LSL stub)
  • ConfigLoader — load/save engine configuration

Data flows use the Lab Streaming Layer (LSL) interface pattern
but are implemented with in-memory queues for now. The interface
is designed for drop-in replacement with pylsl when hardware
integration is needed.

References:
  • §Technical Architecture → Data Output Streams
  • §Standards & APIs → NWB, HDF5, JSON
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections import deque
from dataclasses import asdict
from datetime import datetime
from typing import Dict, List, Optional, Any

from engine.stimulation_engine.schemas import (
    StimulusCommand,
    NeuralDataFrame,
    EngineConfig,
)


# ═══════════════════════════════════════════════════════
# Data Logger
# ═══════════════════════════════════════════════════════

class DataLogger:
    """
    Centralized JSON-lines logger for the stimulation engine.

    All events are written as one-JSON-per-line to a log file,
    with timestamps and event type tags. This provides a complete
    audit trail of stimulation sessions.

    Log format (per line):
      {"timestamp": "...", "type": "stimulus", "data": {...}}
    """

    def __init__(self, log_dir: str = "DATA/stimulation_logs"):
        self.log_dir = log_dir
        self._lock = threading.Lock()
        self._log_file = None
        self._session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._entry_count = 0
        self._initialized = False

    def _ensure_init(self) -> None:
        """Lazily initialize the log file."""
        if self._initialized:
            return
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            log_path = os.path.join(
                self.log_dir, f"session_{self._session_id}.jsonl"
            )
            self._log_file = open(log_path, "a", encoding="utf-8")
            self._initialized = True
        except OSError as e:
            print(f"[DataLogger] Warning: Could not create log file: {e}")
            self._initialized = True  # Don't retry

    def _write_entry(self, entry_type: str, data: Any) -> None:
        """Write a single log entry."""
        with self._lock:
            self._ensure_init()

            entry = {
                "timestamp": datetime.now().isoformat(),
                "session": self._session_id,
                "seq": self._entry_count,
                "type": entry_type,
                "data": data,
            }

            if self._log_file and not self._log_file.closed:
                try:
                    self._log_file.write(json.dumps(entry, default=str) + "\n")
                    self._log_file.flush()
                except Exception:
                    pass  # Silent fail — logging should never crash the system

            self._entry_count += 1

    def log_stimulus(self, command: StimulusCommand) -> None:
        """Log a stimulus command."""
        self._write_entry("stimulus", {
            "electrode_id": command.electrode_id,
            "amplitude_mA": command.waveform.amplitude_mA,
            "pulse_width_us": command.waveform.pulse_width_us,
            "frequency_hz": command.waveform.frequency_hz,
            "charge_per_phase_uC": command.waveform.charge_per_phase_uC,
        })

    def log_neural_data(self, frame: NeuralDataFrame) -> None:
        """Log a neural data frame (summary only — not raw samples)."""
        self._write_entry("neural_data", {
            "timestamp_ms": frame.timestamp_ms,
            "num_channels": frame.num_channels,
            "num_samples": frame.num_samples,
            "sample_rate_hz": frame.sample_rate_hz,
        })

    def log_biomarkers(self, biomarkers: Dict[str, float]) -> None:
        """Log extracted biomarker values."""
        self._write_entry("biomarkers", biomarkers)

    def log_control_action(
        self,
        controller_type: str,
        measurement: float,
        setpoint: float,
        output: float,
        info: Optional[Dict] = None,
    ) -> None:
        """Log a control algorithm action."""
        self._write_entry("control", {
            "controller": controller_type,
            "measurement": measurement,
            "setpoint": setpoint,
            "output": output,
            "info": info or {},
        })

    def log_safety_event(self, event_dict: Dict) -> None:
        """Log a safety event."""
        self._write_entry("safety", event_dict)

    def log_system_event(self, event: str, details: str = "") -> None:
        """Log a general system event (start, stop, config change, etc.)."""
        self._write_entry("system", {"event": event, "details": details})

    def close(self) -> None:
        """Close the log file."""
        with self._lock:
            if self._log_file and not self._log_file.closed:
                self._log_file.close()

    @property
    def entry_count(self) -> int:
        return self._entry_count


# ═══════════════════════════════════════════════════════
# Stream Manager (LSL Stub)
# ═══════════════════════════════════════════════════════

class StreamManager:
    """
    In-memory data stream transport, mimicking Lab Streaming Layer (LSL).

    Each "outlet" is a named queue that producers push to.
    Each "inlet" subscribes to a named queue and can pull data.

    This provides the same interface as pylsl so hardware integration
    is a drop-in replacement:
      - create_outlet(name, channels, rate) → outlet_id
      - push_sample(outlet_id, data)
      - create_inlet(name) → inlet_id
      - pull_sample(inlet_id) → data or None

    Reference: §Technical Architecture → LSL middleware
    """

    def __init__(self, max_buffer_size: int = 1000):
        self._streams: Dict[str, deque] = {}
        self._stream_info: Dict[str, Dict] = {}
        self._lock = threading.Lock()
        self._max_buffer = max_buffer_size

    def create_outlet(
        self,
        name: str,
        channel_count: int = 1,
        sample_rate: float = 0.0,
        channel_format: str = "float32",
    ) -> str:
        """
        Create a data output stream.

        Args:
            name: Unique stream name (e.g. "neural_data", "biomarkers").
            channel_count: Number of data channels.
            sample_rate: Nominal sample rate (0 = irregular).
            channel_format: Data type ('float32', 'int32', 'string').

        Returns:
            Stream ID (same as name for simplicity).
        """
        with self._lock:
            self._streams[name] = deque(maxlen=self._max_buffer)
            self._stream_info[name] = {
                "name": name,
                "channel_count": channel_count,
                "sample_rate": sample_rate,
                "channel_format": channel_format,
                "created_at": datetime.now().isoformat(),
                "sample_count": 0,
            }
        return name

    def push_sample(self, stream_id: str, data: Any, timestamp: Optional[float] = None) -> None:
        """
        Push a sample to a stream.

        Args:
            stream_id: The stream to push to.
            data: Sample data (list of floats, dict, etc.).
            timestamp: Optional timestamp (seconds). Uses current time if None.
        """
        if timestamp is None:
            timestamp = time.time()

        with self._lock:
            if stream_id in self._streams:
                self._streams[stream_id].append({
                    "timestamp": timestamp,
                    "data": data,
                })
                self._stream_info[stream_id]["sample_count"] += 1

    def pull_sample(self, stream_id: str, timeout: float = 0.0) -> Optional[Dict]:
        """
        Pull the oldest sample from a stream.

        Args:
            stream_id: The stream to pull from.
            timeout: Not used in this in-memory implementation.

        Returns:
            {"timestamp": float, "data": Any} or None if empty.
        """
        with self._lock:
            if stream_id in self._streams and len(self._streams[stream_id]) > 0:
                return self._streams[stream_id].popleft()
        return None

    def pull_all(self, stream_id: str) -> List[Dict]:
        """Pull all available samples from a stream."""
        with self._lock:
            if stream_id not in self._streams:
                return []
            samples = list(self._streams[stream_id])
            self._streams[stream_id].clear()
            return samples

    def peek_latest(self, stream_id: str) -> Optional[Dict]:
        """Peek at the most recent sample without removing it."""
        with self._lock:
            if stream_id in self._streams and len(self._streams[stream_id]) > 0:
                return self._streams[stream_id][-1]
        return None

    def get_stream_info(self, stream_id: str) -> Optional[Dict]:
        """Get metadata about a stream."""
        with self._lock:
            return self._stream_info.get(stream_id)

    def list_streams(self) -> List[str]:
        """List all active stream names."""
        with self._lock:
            return list(self._streams.keys())

    def destroy_outlet(self, stream_id: str) -> None:
        """Remove a stream."""
        with self._lock:
            self._streams.pop(stream_id, None)
            self._stream_info.pop(stream_id, None)


# ═══════════════════════════════════════════════════════
# Config Loader
# ═══════════════════════════════════════════════════════

class ConfigLoader:
    """
    Loads, validates, and saves engine configuration.

    Supports JSON format. Config schema is defined by EngineConfig dataclass.
    """

    @staticmethod
    def load(path: str) -> EngineConfig:
        """
        Load configuration from a JSON file.

        Args:
            path: Path to config file.

        Returns:
            EngineConfig instance.

        Raises:
            FileNotFoundError: If config file doesn't exist.
            json.JSONDecodeError: If config is malformed.
        """
        return EngineConfig.from_file(path)

    @staticmethod
    def save(config: EngineConfig, path: str) -> None:
        """Save configuration to a JSON file."""
        config.save(path)

    @staticmethod
    def create_default(path: str) -> EngineConfig:
        """Create and save a default configuration file."""
        config = EngineConfig()
        config.save(path)
        return config

    @staticmethod
    def validate(config: EngineConfig) -> List[str]:
        """
        Validate a configuration and return a list of warnings/errors.

        Returns:
            List of validation messages (empty = all OK).
        """
        issues = []

        if config.sample_rate_hz <= 0:
            issues.append("sample_rate_hz must be positive")
        if config.control_loop_rate_hz <= 0:
            issues.append("control_loop_rate_hz must be positive")
        if config.simulation_dt_ms <= 0:
            issues.append("simulation_dt_ms must be positive")
        if config.safety_max_amplitude_mA <= 0:
            issues.append("safety_max_amplitude_mA must be positive")
        if not config.electrodes:
            issues.append("At least one electrode must be configured")
        if config.target_setpoint < 0:
            issues.append("target_setpoint should be non-negative")

        valid_controllers = ["pid", "lqr", "mpc", "adaptive_filter", "reinforcement_learning"]
        if config.controller_type not in valid_controllers:
            issues.append(f"Unknown controller_type '{config.controller_type}'. "
                          f"Valid: {valid_controllers}")

        valid_models = ["hodgkin_huxley", "izhikevich", "neural_population"]
        if config.neuron_model_type not in valid_models:
            issues.append(f"Unknown neuron_model_type '{config.neuron_model_type}'. "
                          f"Valid: {valid_models}")

        return issues
