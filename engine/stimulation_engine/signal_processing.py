"""
Stimulation Engine — Signal Processing & Biomarker Extraction
─────────────────────────────────────────────────────────────
DSP pipeline for neural signals: filtering, spectral analysis,
spike detection, and biomarker computation.

Key biomarkers for DBS closed-loop control:
  • Beta-band power (13–30 Hz) — Parkinson's disease
  • Spike rate — general neural activity
  • Phase coherence — synchronization measure

References:
  • §Signal & Data Processing
  • §Control Algorithms → target beta-band oscillations
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Optional, Tuple

import numpy as np


# ═══════════════════════════════════════════════════════
# Neural Signal Processor
# ═══════════════════════════════════════════════════════

class NeuralSignalProcessor:
    """
    Digital signal processing pipeline for neural recordings.
    Implements filtering, spectral analysis, and feature extraction
    using numpy/scipy-compatible algorithms.
    """

    @staticmethod
    def bandpass_filter(
        signal: np.ndarray,
        low_hz: float,
        high_hz: float,
        fs: float,
        order: int = 4,
    ) -> np.ndarray:
        """
        Apply a Butterworth bandpass filter to the signal.

        Uses a manual implementation to avoid hard scipy.signal dependency
        at import time. Falls back to a simple FFT-based filter.

        Args:
            signal: 1D array of samples.
            low_hz: Lower cutoff frequency (Hz).
            high_hz: Upper cutoff frequency (Hz).
            fs: Sampling rate (Hz).
            order: Filter order (used with scipy if available).

        Returns:
            Filtered signal (same length as input).
        """
        try:
            from scipy.signal import butter, filtfilt
            nyq = 0.5 * fs
            low = low_hz / nyq
            high = high_hz / nyq
            # Clamp to valid range
            low = max(low, 0.001)
            high = min(high, 0.999)
            if low >= high:
                return signal
            b, a = butter(order, [low, high], btype='band')
            # Pad signal if too short for filtfilt
            if len(signal) < 3 * max(len(b), len(a)):
                return signal
            return filtfilt(b, a, signal)
        except ImportError:
            # Fallback: FFT-based bandpass
            return NeuralSignalProcessor._fft_bandpass(signal, low_hz, high_hz, fs)

    @staticmethod
    def _fft_bandpass(
        signal: np.ndarray,
        low_hz: float,
        high_hz: float,
        fs: float,
    ) -> np.ndarray:
        """FFT-based bandpass filter (fallback when scipy unavailable)."""
        n = len(signal)
        if n < 2:
            return signal

        fft_vals = np.fft.rfft(signal)
        freqs = np.fft.rfftfreq(n, d=1.0 / fs)

        # Zero out frequencies outside the band
        mask = (freqs >= low_hz) & (freqs <= high_hz)
        fft_vals[~mask] = 0.0

        return np.fft.irfft(fft_vals, n=n)

    @staticmethod
    def compute_band_power(
        signal: np.ndarray,
        band: Tuple[float, float],
        fs: float,
    ) -> float:
        """
        Compute spectral power in a frequency band.

        Uses Welch's method if scipy available, otherwise periodogram via FFT.

        Args:
            signal: 1D array of samples.
            band: (low_hz, high_hz) frequency band.
            fs: Sampling rate (Hz).

        Returns:
            Average power spectral density in the band (µV²/Hz).
        """
        if len(signal) < 4:
            return 0.0

        try:
            from scipy.signal import welch
            nperseg = min(len(signal), int(fs * 2))  # 2-second windows max
            nperseg = max(nperseg, 4)
            freqs, psd = welch(signal, fs=fs, nperseg=nperseg)
        except ImportError:
            # Fallback: simple periodogram
            freqs, psd = NeuralSignalProcessor._simple_periodogram(signal, fs)

        # Extract band
        mask = (freqs >= band[0]) & (freqs <= band[1])
        if not np.any(mask):
            return 0.0

        return float(np.mean(psd[mask]))

    @staticmethod
    def _simple_periodogram(
        signal: np.ndarray,
        fs: float,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Simple periodogram using FFT."""
        n = len(signal)
        fft_vals = np.fft.rfft(signal)
        psd = (np.abs(fft_vals) ** 2) / (n * fs)
        psd[1:-1] *= 2  # double non-DC, non-Nyquist
        freqs = np.fft.rfftfreq(n, d=1.0 / fs)
        return freqs, psd

    @staticmethod
    def compute_phase(
        signal: np.ndarray,
        freq_hz: float,
        fs: float,
    ) -> np.ndarray:
        """
        Compute instantaneous phase of the signal at a target frequency
        using the analytic signal (Hilbert transform).

        Args:
            signal: 1D array of samples.
            freq_hz: Target frequency (Hz) — used for narrowband filtering.
            fs: Sampling rate (Hz).

        Returns:
            Array of instantaneous phase values (radians) [-π, π].
        """
        # Narrowband filter around target frequency
        bw = max(2.0, freq_hz * 0.2)  # 20% bandwidth
        filtered = NeuralSignalProcessor.bandpass_filter(
            signal, freq_hz - bw / 2, freq_hz + bw / 2, fs
        )

        try:
            from scipy.signal import hilbert
            analytic = hilbert(filtered)
            phase = np.angle(analytic)
        except ImportError:
            # Fallback: simple FFT-based Hilbert
            n = len(filtered)
            fft_vals = np.fft.fft(filtered)
            # Zero negative frequencies
            h = np.zeros(n)
            if n > 0:
                h[0] = 1
                if n % 2 == 0:
                    h[n // 2] = 1
                    h[1:n // 2] = 2
                else:
                    h[1:(n + 1) // 2] = 2
            analytic = np.fft.ifft(fft_vals * h)
            phase = np.angle(analytic)

        return phase

    @staticmethod
    def detect_spikes(
        signal: np.ndarray,
        threshold: float = -30.0,
        min_separation_samples: int = 10,
    ) -> np.ndarray:
        """
        Detect spikes by threshold crossing (downward or upward).

        Args:
            signal: 1D array of membrane potential (mV) or neural signal.
            threshold: Voltage threshold for spike detection (mV).
            min_separation_samples: Minimum samples between spikes (refractory).

        Returns:
            Array of spike indices.
        """
        if len(signal) < 2:
            return np.array([], dtype=int)

        # Find upward threshold crossings
        above = signal > threshold
        crossings = np.where(np.diff(above.astype(int)) == 1)[0]

        if len(crossings) == 0:
            return np.array([], dtype=int)

        # Enforce refractory period
        filtered = [crossings[0]]
        for idx in crossings[1:]:
            if idx - filtered[-1] >= min_separation_samples:
                filtered.append(idx)

        return np.array(filtered, dtype=int)

    @staticmethod
    def extract_biomarkers(
        signal: np.ndarray,
        fs: float,
        spike_threshold: float = -30.0,
    ) -> Dict[str, float]:
        """
        Extract all relevant biomarkers from a neural signal segment.

        Returns dict with:
          - beta_power: Power in beta band (13–30 Hz)
          - alpha_power: Power in alpha band (8–13 Hz)
          - gamma_power: Power in gamma band (30–100 Hz)
          - spike_rate: Spikes per second
          - rms_amplitude: Root-mean-square amplitude
          - mean_potential: Average membrane potential
        """
        biomarkers = {}

        # Spectral biomarkers
        biomarkers["beta_power"] = NeuralSignalProcessor.compute_band_power(
            signal, (13.0, 30.0), fs
        )
        biomarkers["alpha_power"] = NeuralSignalProcessor.compute_band_power(
            signal, (8.0, 13.0), fs
        )
        biomarkers["gamma_power"] = NeuralSignalProcessor.compute_band_power(
            signal, (30.0, 100.0), fs
        )

        # Spike rate
        spikes = NeuralSignalProcessor.detect_spikes(signal, spike_threshold)
        duration_s = len(signal) / fs
        biomarkers["spike_rate"] = len(spikes) / max(duration_s, 0.001)

        # Amplitude statistics
        biomarkers["rms_amplitude"] = float(np.sqrt(np.mean(signal ** 2)))
        biomarkers["mean_potential"] = float(np.mean(signal))

        return biomarkers


# ═══════════════════════════════════════════════════════
# Biomarker Tracker
# ═══════════════════════════════════════════════════════

class BiomarkerTracker:
    """
    Sliding window tracker for biomarker trends over time.
    Maintains a history of biomarker values and computes
    running statistics (mean, trend, variance).

    Used by the controller to monitor whether the target
    biomarker is converging, diverging, or stable.
    """

    def __init__(self, window_size: int = 100, biomarker_names: Optional[list] = None):
        """
        Args:
            window_size: Number of historical samples to keep.
            biomarker_names: Names of biomarkers to track.
                            Default: ["beta_power", "spike_rate"]
        """
        if biomarker_names is None:
            biomarker_names = ["beta_power", "spike_rate", "rms_amplitude"]

        self.window_size = window_size
        self.biomarker_names = biomarker_names
        self._history: Dict[str, deque] = {
            name: deque(maxlen=window_size)
            for name in biomarker_names
        }

    def update(self, biomarkers: Dict[str, float]) -> None:
        """
        Push new biomarker values into the tracker.

        Args:
            biomarkers: Dict of biomarker_name → value.
        """
        for name in self.biomarker_names:
            if name in biomarkers:
                self._history[name].append(biomarkers[name])

    def get_current(self, name: str) -> Optional[float]:
        """Get the most recent value of a biomarker."""
        if name in self._history and len(self._history[name]) > 0:
            return self._history[name][-1]
        return None

    def get_mean(self, name: str) -> Optional[float]:
        """Get the running mean of a biomarker."""
        if name in self._history and len(self._history[name]) > 0:
            return float(np.mean(list(self._history[name])))
        return None

    def get_std(self, name: str) -> Optional[float]:
        """Get the running standard deviation."""
        if name in self._history and len(self._history[name]) > 1:
            return float(np.std(list(self._history[name])))
        return None

    def get_trend(self, name: str) -> Optional[str]:
        """
        Estimate the current trend of a biomarker.

        Returns:
            'rising', 'falling', 'stable', or None if insufficient data.
        """
        if name not in self._history or len(self._history[name]) < 5:
            return None

        recent = list(self._history[name])
        half = len(recent) // 2
        first_half_mean = np.mean(recent[:half])
        second_half_mean = np.mean(recent[half:])

        diff = second_half_mean - first_half_mean
        threshold = max(abs(first_half_mean) * 0.05, 1e-6)  # 5% change

        if diff > threshold:
            return "rising"
        elif diff < -threshold:
            return "falling"
        else:
            return "stable"

    def get_all_current(self) -> Dict[str, Optional[float]]:
        """Get current values for all tracked biomarkers."""
        return {name: self.get_current(name) for name in self.biomarker_names}

    def get_summary(self) -> Dict[str, dict]:
        """Get complete summary for all biomarkers."""
        summary = {}
        for name in self.biomarker_names:
            summary[name] = {
                "current": self.get_current(name),
                "mean": self.get_mean(name),
                "std": self.get_std(name),
                "trend": self.get_trend(name),
                "n_samples": len(self._history[name]),
            }
        return summary
