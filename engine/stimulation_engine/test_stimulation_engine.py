import unittest
import numpy as np
import os
import shutil
import tempfile
import json
from engine.stimulation_engine.schemas import (
    ElectrodeConfig,
    PulseWaveform,
    StimulusCommand,
    NeuralDataFrame,
    SystemState,
    EngineConfig,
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
    PIDController,
    LQRController,
    MPCController,
    AdaptiveFilterController,
    RLControllerStub,
    create_controller,
)
from engine.stimulation_engine.safety_watchdog import SafetyWatchdog, SafetyLimits
from engine.stimulation_engine.data_io import DataLogger, StreamManager, ConfigLoader
from engine.stimulation_engine.orchestrator import StimulationEngine


class TestSchemas(unittest.TestCase):
    def test_pulse_waveform(self):
        pw = PulseWaveform(amplitude_mA=2.0, pulse_width_us=100.0, frequency_hz=100.0)
        self.assertAlmostEqual(pw.charge_per_phase_uC, 0.2)
        self.assertAlmostEqual(pw.period_ms, 10.0)
        
        d = pw.to_dict()
        self.assertEqual(d["amplitude_mA"], 2.0)
        self.assertEqual(d["charge_per_phase_uC"], 0.2)

    def test_stimulus_command_json(self):
        cmd = StimulusCommand(electrode_id=2, waveform=PulseWaveform(amplitude_mA=1.5, pulse_width_us=50.0, frequency_hz=150.0))
        json_str = cmd.to_json()
        parsed = json.loads(json_str)
        self.assertEqual(parsed["electrode"], 2)
        self.assertAlmostEqual(parsed["amplitude"], 1.5)
        self.assertAlmostEqual(parsed["pulse_width"], 50e-6)

        cmd2 = StimulusCommand.from_json(json_str)
        self.assertEqual(cmd2.electrode_id, 2)
        self.assertAlmostEqual(cmd2.waveform.amplitude_mA, 1.5)
        self.assertAlmostEqual(cmd2.waveform.pulse_width_us, 50.0)


class TestNeuralModels(unittest.TestCase):
    def test_hodgkin_huxley(self):
        neuron = HodgkinHuxleyNeuron()
        # Test a single step with some external current
        v = neuron.step(0.01, I_ext=10.0)
        self.assertTrue(isinstance(v, float))
        
        # Test simulate method
        traces = neuron.simulate(duration_ms=5.0, dt=0.01, I_ext_fn=lambda t: 10.0)
        self.assertIn("t", traces)
        self.assertIn("V", traces)
        self.assertTrue(len(traces["t"]) > 100)

    def test_izhikevich(self):
        neuron = IzhikevichNeuron.regular_spiking()
        v, fired = neuron.step(0.1, I_ext=10.0)
        self.assertTrue(isinstance(v, float))
        self.assertTrue(isinstance(fired, bool))

    def test_neural_population(self):
        pop = NeuralPopulation()
        new_state = pop.step(0.1, u_E=5.0, u_I=0.0)
        self.assertEqual(len(new_state), 2)

        A, B, C = pop.get_state_matrices()
        self.assertEqual(A.shape, (2, 2))
        self.assertEqual(B.shape, (2, 2))
        self.assertEqual(C.shape, (1, 2))

    def test_volume_conductor(self):
        vc = VolumeConductor()
        electrodes = [
            ElectrodeConfig(electrode_id=0, position=(0.0, 0.0, 0.0)),
            ElectrodeConfig(electrode_id=1, position=(1.0, 0.0, 0.0)),
        ]
        # Shape must be (N, 3) where N >= 1 for distance calculations in matrix operations
        eval_points = np.array([[0.5, 0.5, 0.5]])
        field_val = vc.compute_field(electrodes, eval_points)
        self.assertEqual(len(field_val), 1)
        self.assertTrue(isinstance(field_val[0], float))


class TestSignalProcessing(unittest.TestCase):
    def test_dsp(self):
        # Create a synthetic 20Hz signal (part of beta band 13-30Hz)
        fs = 1000.0
        t = np.arange(0, 1.0, 1.0/fs)
        signal = np.sin(2 * np.pi * 20.0 * t) + 0.1 * np.random.randn(len(t))

        filtered = NeuralSignalProcessor.bandpass_filter(signal, 13.0, 30.0, fs)
        self.assertEqual(len(filtered), len(signal))

        bp = NeuralSignalProcessor.compute_band_power(signal, (13.0, 30.0), fs)
        self.assertTrue(bp > 0.0)

        phase = NeuralSignalProcessor.compute_phase(signal, 20.0, fs)
        self.assertEqual(len(phase), len(signal))

        spikes = NeuralSignalProcessor.detect_spikes(signal, threshold=0.8)
        self.assertTrue(isinstance(spikes, np.ndarray))


class TestControllers(unittest.TestCase):
    def test_pid(self):
        pid = PIDController(Kp=1.0, Ki=0.1, Kd=0.05, dt=0.01)
        u = pid.compute_action(0.5, setpoint=1.0)
        self.assertTrue(u > 0)
        pid.reset()

    def test_lqr(self):
        # Setup LQR with standard matrices
        A = np.array([[0.0, 1.0], [-2.0, -3.0]])
        B = np.array([[0.0], [1.0]])
        Q = np.eye(2)
        R = np.array([[1.0]])
        lqr = LQRController(A, B, Q, R)
        u = lqr.compute_action(0.5, setpoint=0.0)
        self.assertTrue(isinstance(u, float))

    def test_mpc(self):
        A = np.array([[0.9]])
        B = np.array([[0.1]])
        C = np.array([[1.0]])
        mpc = MPCController(A, B, C, horizon=3)
        u = mpc.compute_action(0.5, setpoint=0.0)
        self.assertTrue(isinstance(u, float))

    def test_adaptive(self):
        adaptive = AdaptiveFilterController()
        u = adaptive.compute_action(0.5, setpoint=1.0)
        self.assertTrue(isinstance(u, float))

    def test_rl(self):
        rl = RLControllerStub()
        u = rl.compute_action(0.5, setpoint=1.0)
        self.assertTrue(isinstance(u, float))


class TestSafetyWatchdog(unittest.TestCase):
    def test_safety_checks(self):
        watchdog = SafetyWatchdog()
        # Test charge balance check
        pw_balanced = PulseWaveform(amplitude_mA=1.0, is_charge_balanced=True)
        self.assertTrue(watchdog.check_charge_balance(pw_balanced))

        # Current limits
        self.assertTrue(watchdog.check_current_limits(2.0))
        self.assertFalse(watchdog.check_current_limits(15.0))

        # Clamping
        cmd = StimulusCommand(electrode_id=0, waveform=PulseWaveform(amplitude_mA=15.0))
        # Ensure validate_and_clamp clamps amplitude down to max_amplitude
        clamped = watchdog.validate_and_clamp(cmd)
        self.assertIsNotNone(clamped)
        self.assertLessEqual(clamped.waveform.amplitude_mA, 10.0)


class TestDataIO(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_logging_and_config(self):
        log_path = self.test_dir
        logger = DataLogger(log_path)
        logger.log_safety_event({"detail": "unit test"})
        logger.close()
        
        # Look for the generated session file in the test dir
        files = os.listdir(self.test_dir)
        self.assertTrue(any(f.endswith(".jsonl") for f in files))

        # Test config loader
        config = EngineConfig(log_directory=self.test_dir)
        config_path = os.path.join(self.test_dir, "config.json")
        ConfigLoader.save(config, config_path)
        
        loaded = ConfigLoader.load(config_path)
        self.assertEqual(loaded.log_directory, self.test_dir)


class TestOrchestrator(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        # Allow the logger to close if it held any open files
        pass

    def test_engine_sandbox(self):
        config = EngineConfig(
            log_directory=self.test_dir,
            neuron_model_type="izhikevich",
            controller_type="pid",
        )
        engine = StimulationEngine(config)
        
        try:
            # Run a short simulation sandbox
            history = engine.run_simulation(duration_ms=10.0, dt_ms=1.0)
            self.assertIn("t", history)
            self.assertIn("V", history)
            self.assertIn("u", history)
            self.assertTrue(len(history["t"]) > 0)
        finally:
            engine.close()
            # Clean up directory manually if rmtree failed in tearDown due to file lock
            try:
                shutil.rmtree(self.test_dir)
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
