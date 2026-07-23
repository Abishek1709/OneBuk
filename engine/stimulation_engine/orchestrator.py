"""
Stimulation Engine — Orchestrator (Main Engine)
────────────────────────────────────────────────
The central coordinator ("Control Room") that wires all modules together:
  1. Neural models (simulation sandbox)
  2. Signal processing (biomarker extraction)
  3. Controllers (feedback algorithms)
  4. Safety watchdog (parameter validation)
  5. Data I/O (logging and streams)

Implements the closed-loop cycle:
  Read neural data → Extract biomarkers → Controller computes action
  → Safety validates → Apply stimulus → Log everything

The engine can run in two modes:
  • SIMULATION: Fully in-silico using neural models
  • HARDWARE (future): Connected to real devices via LSL/TCP

API (mirrors §Interoperability):
  set_stimulus(electrode_id, waveform, timing)
  get_neural_data(stream_name) → NeuralDataFrame
  get_biomarkers() → dict
  get_state() → StimulationState
  start() / stop() / pause() / emergency_stop()
  run_simulation(duration, dt, controller_type, model_type)

References:
  • §Technical Architecture → "Control Room" orchestration
  • §Interoperability → API specification
  • Figure 1 → modular component diagram
"""

from __future__ import annotations

import time
import threading
from typing import Optional, Dict, List, Callable

import numpy as np

from engine.stimulation_engine.schemas import (
    ElectrodeConfig,
    PulseWaveform,
    StimulusCommand,
    NeuralDataFrame,
    StimulationState,
    EngineConfig,
    SystemState,
    ControllerType,
    NeuronModelType,
)
from engine.stimulation_engine.neural_models import (
    HodgkinHuxleyNeuron,
    IzhikevichNeuron,
    NeuralPopulation,
    VolumeConductor,
)
from engine.stimulation_engine.signal_processing import (
    NeuralSignalProcessor,
    BiomarkerTracker,
)
from engine.stimulation_engine.controllers import (
    BaseController,
    PIDController,
    LQRController,
    create_controller,
)
from engine.stimulation_engine.safety_watchdog import (
    SafetyWatchdog,
    SafetyLimits,
)
from engine.stimulation_engine.data_io import (
    DataLogger,
    StreamManager,
)


class StimulationEngine:
    """
    Top-level Neural Stimulation Engine coordinator.

    Wires together all sub-modules and manages the closed-loop
    control cycle. Follows the Dareplane-style modular architecture
    where each component runs independently and communicates
    through defined interfaces.

    Example usage:
        engine = StimulationEngine()
        results = engine.run_simulation(
            duration_ms=1000,
            dt_ms=0.01,
            controller_type="pid",
            model_type="izhikevich",
        )
        print(f"Spikes: {results['spike_count']}")
        print(f"Final beta power: {results['final_biomarkers']['beta_power']}")
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        """
        Initialize the stimulation engine.

        Args:
            config: Engine configuration. Uses defaults if None.
        """
        self.config = config or EngineConfig()

        # ─── Sub-modules ───
        self.safety = SafetyWatchdog(SafetyLimits(
            max_amplitude_mA=self.config.safety_max_amplitude_mA,
            max_charge_density_uC_cm2=self.config.safety_max_charge_density,
            max_frequency_hz=self.config.safety_max_frequency_hz,
        ))
        self.logger = DataLogger(self.config.log_directory)
        self.streams = StreamManager()
        self.signal_processor = NeuralSignalProcessor()
        self.biomarker_tracker = BiomarkerTracker()
        self.volume_conductor = VolumeConductor()

        # ─── State ───
        self._state = StimulationState()
        self._neural_model = None
        self._controller: Optional[BaseController] = None
        self._active_commands: List[StimulusCommand] = []
        self._lock = threading.Lock()
        self._running = False

        # ─── Create default streams ───
        self.streams.create_outlet("neural_data", channel_count=1, sample_rate=self.config.sample_rate_hz)
        self.streams.create_outlet("biomarkers", channel_count=6)
        self.streams.create_outlet("stimulus", channel_count=4)

        self.logger.log_system_event("engine_init", f"Config: {self.config.controller_type}, {self.config.neuron_model_type}")

    # ═══════════════════════════════════════════════════
    # Model & Controller Setup
    # ═══════════════════════════════════════════════════

    def _create_neural_model(self, model_type: str):
        """Instantiate the appropriate neural model."""
        if model_type == NeuronModelType.HODGKIN_HUXLEY.value:
            return HodgkinHuxleyNeuron()
        elif model_type == NeuronModelType.IZHIKEVICH.value:
            return IzhikevichNeuron.regular_spiking()
        elif model_type == NeuronModelType.NEURAL_POPULATION.value:
            return NeuralPopulation()
        else:
            raise ValueError(f"Unknown model type: {model_type}")

    def _create_controller(self, controller_type: str, **kwargs) -> BaseController:
        """Instantiate the appropriate controller."""
        return create_controller(controller_type, **kwargs)

    # ═══════════════════════════════════════════════════
    # Public API
    # ═══════════════════════════════════════════════════

    def set_stimulus(
        self,
        electrode_id: int,
        amplitude_mA: float = 1.0,
        pulse_width_us: float = 60.0,
        frequency_hz: float = 130.0,
        duration_ms: float = 0.0,
    ) -> Optional[StimulusCommand]:
        """
        Set stimulation parameters for an electrode.

        API spec from §Interoperability:
          { "electrode": 3, "amplitude": 2.5, "pulse_width": 60e-6, "freq": 130 }

        Returns:
            The validated StimulusCommand, or None if rejected by safety.
        """
        waveform = PulseWaveform(
            amplitude_mA=amplitude_mA,
            pulse_width_us=pulse_width_us,
            frequency_hz=frequency_hz,
        )
        command = StimulusCommand(
            electrode_id=electrode_id,
            waveform=waveform,
            duration_ms=duration_ms,
        )

        # Find electrode config
        electrode = None
        for e in self.config.electrodes:
            if e.electrode_id == electrode_id:
                electrode = e
                break

        # Safety validation + clamping
        safe_command = self.safety.validate_and_clamp(command, electrode)
        if safe_command is None:
            self.logger.log_system_event(
                "stimulus_rejected",
                f"Electrode {electrode_id}, amp={amplitude_mA} mA",
            )
            return None

        # Register as active
        with self._lock:
            self._active_commands.append(safe_command)

        self.logger.log_stimulus(safe_command)
        self.streams.push_sample("stimulus", {
            "electrode": electrode_id,
            "amplitude": safe_command.waveform.amplitude_mA,
            "frequency": safe_command.waveform.frequency_hz,
        })

        return safe_command

    def get_neural_data(self, stream_name: str = "neural_data") -> Optional[Dict]:
        """
        Get the latest neural data from a stream.

        Returns:
            Dict with timestamp and data, or None if empty.
        """
        return self.streams.peek_latest(stream_name)

    def get_biomarkers(self) -> Dict[str, float]:
        """Get the latest biomarker values."""
        return self.biomarker_tracker.get_all_current()

    def get_state(self) -> StimulationState:
        """Get the current system state snapshot."""
        with self._lock:
            self._state.active_commands = list(self._active_commands)
        self._state.biomarkers = {
            k: v for k, v in self.biomarker_tracker.get_all_current().items()
            if v is not None
        }
        self._state.safety_flags = [
            e.details for e in self.safety.log.get_failures()[-3:]
        ]
        return self._state

    def start(self) -> None:
        """Start the engine (set state to RUNNING)."""
        self._state.system_state = SystemState.RUNNING
        self._running = True
        self.safety.heartbeat()
        self.logger.log_system_event("engine_start")

    def stop(self) -> None:
        """Stop the engine gracefully."""
        self._running = False
        self._state.system_state = SystemState.IDLE
        with self._lock:
            self._active_commands.clear()
        self.logger.log_system_event("engine_stop")

    def pause(self) -> None:
        """Pause the engine (can resume)."""
        self._running = False
        self._state.system_state = SystemState.PAUSED
        self.logger.log_system_event("engine_pause")

    def emergency_stop(self, reason: str = "Manual") -> None:
        """Trigger emergency stop via safety watchdog."""
        self._running = False
        self._state.system_state = SystemState.EMERGENCY_STOP
        with self._lock:
            self._active_commands.clear()
        self.safety.emergency_stop(reason)
        self.logger.log_system_event("emergency_stop", reason)

    # ═══════════════════════════════════════════════════
    # Closed-Loop Simulation (Sandbox)
    # ═══════════════════════════════════════════════════

    def run_simulation(
        self,
        duration_ms: float = 1000.0,
        dt_ms: float = 0.01,
        controller_type: Optional[str] = None,
        model_type: Optional[str] = None,
        target_setpoint: Optional[float] = None,
        baseline_current: float = 10.0,
        control_interval_ms: float = 10.0,
        verbose: bool = False,
    ) -> Dict:
        """
        Run a full closed-loop simulation in sandbox mode.

        This is the core simulation pipeline:
          1. Create neural model
          2. Create controller
          3. Run time-stepped simulation:
             - Every control_interval_ms:
               a. Extract biomarkers from recent neural data
               b. Controller computes stimulation action
               c. Safety validates the action
               d. Apply action as external current to neural model
             - Every dt_ms:
               a. Step the neural model
               b. Record data

        Args:
            duration_ms: Total simulation duration (ms).
            dt_ms: Neural model time step (ms).
            controller_type: Controller algorithm (default from config).
            model_type: Neural model (default from config).
            target_setpoint: Biomarker setpoint (default from config).
            baseline_current: Baseline external current for spiking (µA/cm²).
            control_interval_ms: How often to run the control loop (ms).
            verbose: Print progress.

        Returns:
            Dict with simulation results (traces, biomarkers, spike counts, etc.)
        """
        # Setup
        ct = controller_type or self.config.controller_type
        mt = model_type or self.config.neuron_model_type
        setpoint = target_setpoint if target_setpoint is not None else self.config.target_setpoint

        model = self._create_neural_model(mt)
        controller = self._create_controller(ct)

        self.start()
        self.logger.log_system_event(
            "simulation_start",
            f"duration={duration_ms}ms, dt={dt_ms}ms, controller={ct}, model={mt}"
        )

        # Allocate recording arrays
        total_steps = int(duration_ms / dt_ms)
        t_arr = np.zeros(total_steps)
        v_arr = np.zeros(total_steps)
        u_arr = np.zeros(total_steps)  # control output history
        biomarker_history = []

        # Simulation state
        control_steps = int(control_interval_ms / dt_ms)
        current_stim = baseline_current
        spike_count = 0
        window_size = max(100, int(control_interval_ms / dt_ms))
        recent_voltages = []

        if verbose:
            print(f"[SIM] Running {mt} + {ct} for {duration_ms} ms (dt={dt_ms} ms)")
            print(f"[SIM] Setpoint: {setpoint}, Baseline current: {baseline_current} µA/cm²")

        # ─── Main simulation loop ───
        for i in range(total_steps):
            t = i * dt_ms
            t_arr[i] = t

            # Step the neural model
            if isinstance(model, HodgkinHuxleyNeuron):
                V = model.step(dt_ms, current_stim, method="rk4")
                v_arr[i] = V
                fired = V > 0.0 and (i == 0 or v_arr[i - 1] <= 0.0)
            elif isinstance(model, IzhikevichNeuron):
                V, fired = model.step(dt_ms, current_stim)
                v_arr[i] = V
            elif isinstance(model, NeuralPopulation):
                E, I = model.step(dt_ms, current_stim, 0.0)
                v_arr[i] = E
                fired = False
            else:
                v_arr[i] = 0.0
                fired = False

            if fired:
                spike_count += 1

            u_arr[i] = current_stim
            recent_voltages.append(v_arr[i])

            # Keep window bounded
            if len(recent_voltages) > window_size:
                recent_voltages = recent_voltages[-window_size:]

            # ─── Control loop (runs every control_interval_ms) ───
            if i > 0 and i % control_steps == 0:
                # Extract biomarkers from recent neural data
                signal_segment = np.array(recent_voltages)

                # Compute effective sample rate for this segment
                effective_fs = 1.0 / (dt_ms / 1000.0)  # Hz

                biomarkers = self.signal_processor.extract_biomarkers(
                    signal_segment, effective_fs, spike_threshold=0.0
                )
                self.biomarker_tracker.update(biomarkers)
                biomarker_history.append({
                    "t_ms": t,
                    **biomarkers,
                })

                # Push to stream
                self.streams.push_sample("biomarkers", biomarkers)

                # Get current biomarker value (the one we're controlling)
                target_biomarker = self.config.target_biomarker
                measurement = biomarkers.get(target_biomarker, 0.0)

                # Controller computes action
                control_output = controller.compute_action(measurement, setpoint)

                # Safety clamp
                self.safety.heartbeat()
                waveform = PulseWaveform(amplitude_mA=control_output)
                cmd = StimulusCommand(electrode_id=0, waveform=waveform)
                safe_cmd = self.safety.validate_and_clamp(cmd)

                if safe_cmd is not None:
                    # Map stimulation amplitude to external current
                    # (simple linear mapping: mA → µA/cm² for simulation)
                    current_stim = baseline_current + safe_cmd.waveform.amplitude_mA
                else:
                    current_stim = baseline_current  # fallback to baseline

                # Log
                self.logger.log_control_action(
                    ct, measurement, setpoint, control_output,
                    controller.get_info()
                )
                self.logger.log_biomarkers(biomarkers)

                if verbose and (i % (control_steps * 10) == 0):
                    trend = self.biomarker_tracker.get_trend(target_biomarker) or "?"
                    print(
                        f"  t={t:.1f}ms | {target_biomarker}={measurement:.4f} "
                        f"(target={setpoint:.4f}) | stim={current_stim:.2f} | "
                        f"trend={trend} | spikes={spike_count}"
                    )

        # ─── Finalize ───
        self.stop()

        # Final biomarkers
        final_signal = np.array(recent_voltages[-window_size:])
        effective_fs = 1.0 / (dt_ms / 1000.0)
        final_biomarkers = self.signal_processor.extract_biomarkers(
            final_signal, effective_fs, spike_threshold=0.0
        )

        results = {
            "t": t_arr,
            "V": v_arr,
            "u": u_arr,
            "spike_count": spike_count,
            "total_steps": total_steps,
            "duration_ms": duration_ms,
            "dt_ms": dt_ms,
            "controller_type": ct,
            "model_type": mt,
            "target_setpoint": setpoint,
            "final_biomarkers": final_biomarkers,
            "biomarker_history": biomarker_history,
            "biomarker_summary": self.biomarker_tracker.get_summary(),
            "safety_events": len(self.safety.log.get_all()),
            "safety_failures": len(self.safety.log.get_failures()),
            "log_entries": self.logger.entry_count,
        }

        if verbose:
            print(f"\n[SIM] Complete!")
            print(f"  Spikes: {spike_count}")
            print(f"  Final biomarkers: { {k: f'{v:.4f}' for k, v in final_biomarkers.items()} }")
            print(f"  Safety events: {results['safety_events']} (failures: {results['safety_failures']})")
            print(f"  Log entries: {results['log_entries']}")

        return results

    # ═══════════════════════════════════════════════════
    # Utility Methods
    # ═══════════════════════════════════════════════════

    def compute_field_at_points(
        self,
        eval_points: np.ndarray,
        currents_mA: Optional[List[float]] = None,
    ) -> np.ndarray:
        """
        Compute the electric field from all configured electrodes.

        Args:
            eval_points: Array of shape (N, 3) — 3D points to evaluate.
            currents_mA: Current per electrode (default: 1 mA each).

        Returns:
            Potential field at each point (mV).
        """
        return self.volume_conductor.compute_field(
            self.config.electrodes, eval_points, currents_mA
        )

    def get_safety_status(self) -> Dict:
        """Get safety watchdog status."""
        return self.safety.get_status()

    def get_stream_names(self) -> List[str]:
        """List active data streams."""
        return self.streams.list_streams()

    def close(self) -> None:
        """Clean shutdown — close logger, stop engine."""
        self.stop()
        self.logger.close()
