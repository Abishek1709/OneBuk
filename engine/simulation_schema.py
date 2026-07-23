from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class CircuitComponent:
    id: str
    type: str # 'Battery', 'Resistor', 'Wire'
    value: float # V for Battery, Ohm for Resistor
    unit: str
    icon: str = "⚡"

@dataclass
class SimulationTask:
    id: str
    node_id: str
    description: str
    target_current: float
    tolerance: float = 0.05
    available_components: List[CircuitComponent] = field(default_factory=list)
    hint: str = ""

# Seed Data for the Simulation Lab
SIMULATION_TASKS = {
    "EC_05": SimulationTask(
        id="SIM_EC_05_01",
        node_id="EC_05", # Ohm's Law
        description="Build a circuit using a 10V Battery and one 5Ω Resistor to achieve exactly 2.0A of current.",
        target_current=2.0,
        available_components=[
            CircuitComponent("B1", "Battery", 10.0, "V", "🔋"),
            CircuitComponent("R1", "Resistor", 5.0, "Ω", "📉"),
            CircuitComponent("R2", "Resistor", 10.0, "Ω", "📉"),
            CircuitComponent("W1", "Wire", 0.0, "", "🔗")
        ],
        hint="Remember I = V / R."
    ),
    "EC_06": SimulationTask(
        id="SIM_EC_06_01",
        node_id="EC_06", # Series Circuits
        description="Connect two 5Ω resistors to a 10V battery to get 1.0A of current.",
        target_current=1.0,
        available_components=[
            CircuitComponent("B1", "Battery", 10.0, "V", "🔋"),
            CircuitComponent("R1", "Resistor", 5.0, "Ω", "📉"),
            CircuitComponent("R2", "Resistor", 5.0, "Ω", "📉"),
            CircuitComponent("W1", "Wire", 0.0, "", "🔗")
        ]
    )
}
