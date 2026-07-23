"""
Neural Stimulation Engine
─────────────────────────
Open-source modular neural stimulation engine with:
  • Spiking neuron models (Hodgkin–Huxley, Izhikevich)
  • Neural population dynamics (Wilson–Cowan mean-field)
  • Volume conductor field modeling (point-source approx)
  • Closed-loop control (PID, LQR, MPC, RL stub)
  • Safety watchdog (charge balance, current limits)
  • Data I/O and logging
  • Full sandbox simulation

Architecture follows Dareplane-style modularity (independent
components communicating via defined interfaces).
"""

from engine.stimulation_engine.orchestrator import StimulationEngine
from engine.stimulation_engine.schemas import (
    ElectrodeConfig,
    PulseWaveform,
    StimulusCommand,
    NeuralDataFrame,
    StimulationState,
    EngineConfig,
)

__all__ = [
    "StimulationEngine",
    "ElectrodeConfig",
    "PulseWaveform",
    "StimulusCommand",
    "NeuralDataFrame",
    "StimulationState",
    "EngineConfig",
]
