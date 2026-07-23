"""
Stimulation Engine — Data Schemas & Configuration
──────────────────────────────────────────────────
Defines all data types for electrode configuration, pulse waveforms,
stimulus commands, neural data frames, system state, and engine config.

Designed for JSON/YAML serialization to support the REST/TCP API spec:
  { "electrode": 3, "amplitude": 2.5, "pulse_width": 60e-6, "freq": 130 }

References:
  • §Technical Architecture → Standards & APIs
  • §Interoperability with Brain Map Engine/OS
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple
from enum import Enum


# ═══════════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════════

class SystemState(Enum):
    """Engine lifecycle states."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    EMERGENCY_STOP = "emergency_stop"
    ERROR = "error"


class ControllerType(Enum):
    """Available controller algorithms (Table 2 from research)."""
    PID = "pid"
    LQR = "lqr"
    MPC = "mpc"
    ADAPTIVE_FILTER = "adaptive_filter"
    RL = "reinforcement_learning"


class NeuronModelType(Enum):
    """Available neural models."""
    HODGKIN_HUXLEY = "hodgkin_huxley"
    IZHIKEVICH = "izhikevich"
    NEURAL_POPULATION = "neural_population"


# ═══════════════════════════════════════════════════════
# Core Data Types
# ═══════════════════════════════════════════════════════

@dataclass
class ElectrodeConfig:
    """
    Configuration for a single electrode contact.

    Attributes:
        electrode_id: Unique identifier for the electrode.
        position: 3D coordinates (x, y, z) in mm relative to brain reference.
        impedance_ohms: Measured impedance in Ohms (typical: 500–5000 Ω).
        max_charge_density: Maximum safe charge density (µC/cm²).
        surface_area_cm2: Active surface area of electrode tip.
        label: Human-readable label (e.g. "DBS Lead 0, Contact 2").
    """
    electrode_id: int
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    impedance_ohms: float = 1000.0
    max_charge_density: float = 30.0  # µC/cm² — conservative limit
    surface_area_cm2: float = 0.06   # typical DBS contact
    label: str = ""


@dataclass
class PulseWaveform:
    """
    Defines the shape of a single stimulation pulse.

    The waveform is assumed to be a biphasic charge-balanced pulse:
      Phase 1: amplitude_mA for pulse_width_us
      Phase 2: -amplitude_mA for pulse_width_us (charge balance)

    Attributes:
        amplitude_mA: Peak current in milliamps (positive = cathodic first).
        pulse_width_us: Duration of each phase in microseconds.
        frequency_hz: Pulse repetition rate in Hz (e.g. 130 Hz for DBS).
        interphase_gap_us: Dead time between phases in microseconds.
        is_charge_balanced: Whether the waveform is charge-balanced.
    """
    amplitude_mA: float = 1.0
    pulse_width_us: float = 60.0
    frequency_hz: float = 130.0
    interphase_gap_us: float = 10.0
    is_charge_balanced: bool = True

    @property
    def charge_per_phase_uC(self) -> float:
        """Charge delivered per phase: Q = I × t (in µC)."""
        return self.amplitude_mA * (self.pulse_width_us / 1000.0)  # mA × ms = µC

    @property
    def period_ms(self) -> float:
        """Pulse period in milliseconds."""
        if self.frequency_hz <= 0:
            return float('inf')
        return 1000.0 / self.frequency_hz

    def to_dict(self) -> dict:
        d = asdict(self)
        d["charge_per_phase_uC"] = self.charge_per_phase_uC
        d["period_ms"] = self.period_ms
        return d


@dataclass
class StimulusCommand:
    """
    A command to apply stimulation — the core API message.

    Mirrors the JSON spec:
      { "electrode": 3, "amplitude": 2.5, "pulse_width": 60e-6, "freq": 130 }

    Attributes:
        electrode_id: Target electrode.
        waveform: Pulse waveform parameters.
        start_time_ms: When to begin stimulation (relative to session start).
        duration_ms: How long to stimulate (0 = continuous until stopped).
        priority: Command priority (higher = more urgent).
    """
    electrode_id: int = 0
    waveform: PulseWaveform = field(default_factory=PulseWaveform)
    start_time_ms: float = 0.0
    duration_ms: float = 0.0  # 0 = continuous
    priority: int = 0

    def to_json(self) -> str:
        """Serialize to JSON for API transport."""
        return json.dumps({
            "electrode": self.electrode_id,
            "amplitude": self.waveform.amplitude_mA,
            "pulse_width": self.waveform.pulse_width_us * 1e-6,  # convert to seconds
            "freq": self.waveform.frequency_hz,
            "start_time": self.start_time_ms / 1000.0,
            "duration": self.duration_ms / 1000.0,
            "priority": self.priority,
        })

    @classmethod
    def from_json(cls, json_str: str) -> "StimulusCommand":
        """Deserialize from JSON API message."""
        d = json.loads(json_str)
        waveform = PulseWaveform(
            amplitude_mA=d.get("amplitude", 1.0),
            pulse_width_us=d.get("pulse_width", 60e-6) * 1e6,  # seconds → µs
            frequency_hz=d.get("freq", 130.0),
        )
        return cls(
            electrode_id=d.get("electrode", 0),
            waveform=waveform,
            start_time_ms=d.get("start_time", 0) * 1000.0,
            duration_ms=d.get("duration", 0) * 1000.0,
            priority=d.get("priority", 0),
        )


@dataclass
class NeuralDataFrame:
    """
    A timestamped frame of multi-channel neural recordings.

    Attributes:
        timestamp_ms: Time of this frame (ms from session start).
        channel_data: Dict mapping channel_id → list of voltage samples (mV).
        sample_rate_hz: Recording sample rate.
        metadata: Additional info (e.g. amplifier gain, filter settings).
    """
    timestamp_ms: float = 0.0
    channel_data: Dict[int, List[float]] = field(default_factory=dict)
    sample_rate_hz: float = 30000.0  # typical neural recording rate
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def num_channels(self) -> int:
        return len(self.channel_data)

    @property
    def num_samples(self) -> int:
        if not self.channel_data:
            return 0
        return len(next(iter(self.channel_data.values())))


@dataclass
class StimulationState:
    """
    Complete snapshot of the stimulation engine state.

    Attributes:
        system_state: Current lifecycle state.
        active_commands: Currently executing stimulus commands.
        biomarkers: Latest extracted biomarker values.
        safety_flags: Active safety warnings/violations.
        uptime_ms: Time since engine started.
        cycle_count: Number of control loop iterations completed.
    """
    system_state: SystemState = SystemState.IDLE
    active_commands: List[StimulusCommand] = field(default_factory=list)
    biomarkers: Dict[str, float] = field(default_factory=dict)
    safety_flags: List[str] = field(default_factory=list)
    uptime_ms: float = 0.0
    cycle_count: int = 0

    def to_dict(self) -> dict:
        return {
            "system_state": self.system_state.value,
            "active_commands": len(self.active_commands),
            "biomarkers": self.biomarkers,
            "safety_flags": self.safety_flags,
            "uptime_ms": self.uptime_ms,
            "cycle_count": self.cycle_count,
        }


@dataclass
class EngineConfig:
    """
    Full engine configuration — loadable from YAML/JSON.

    Attributes:
        sample_rate_hz: Neural data acquisition rate.
        control_loop_rate_hz: Closed-loop control frequency.
        simulation_dt_ms: Time step for neural model simulation.
        controller_type: Which control algorithm to use.
        neuron_model_type: Which neural model to simulate.
        electrodes: List of electrode configurations.
        safety_max_amplitude_mA: Absolute max stimulation current.
        safety_max_charge_density: Max charge density (µC/cm²).
        safety_max_frequency_hz: Max stimulation frequency.
        target_biomarker: Name of the biomarker to control.
        target_setpoint: Desired biomarker value.
        log_directory: Where to write logs.
    """
    sample_rate_hz: float = 30000.0
    control_loop_rate_hz: float = 100.0   # 10 ms cycle
    simulation_dt_ms: float = 0.01        # 10 µs for HH model
    controller_type: str = ControllerType.PID.value
    neuron_model_type: str = NeuronModelType.IZHIKEVICH.value
    electrodes: List[ElectrodeConfig] = field(default_factory=lambda: [
        ElectrodeConfig(electrode_id=0, label="Default Electrode")
    ])
    safety_max_amplitude_mA: float = 10.0
    safety_max_charge_density: float = 30.0    # µC/cm²
    safety_max_frequency_hz: float = 250.0
    target_biomarker: str = "beta_power"
    target_setpoint: float = 0.5
    log_directory: str = "DATA/stimulation_logs"

    def to_json(self) -> str:
        """Serialize config to JSON string."""
        d = asdict(self)
        return json.dumps(d, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> "EngineConfig":
        """Deserialize config from JSON string."""
        d = json.loads(json_str)
        # Reconstruct electrode configs
        electrodes = [ElectrodeConfig(**e) for e in d.pop("electrodes", [])]
        return cls(electrodes=electrodes, **d)

    @classmethod
    def from_file(cls, path: str) -> "EngineConfig":
        """Load config from a JSON file."""
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_json(f.read())

    def save(self, path: str) -> None:
        """Save config to a JSON file."""
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json())
