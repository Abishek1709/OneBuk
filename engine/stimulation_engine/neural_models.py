"""
Stimulation Engine — Neural Models
───────────────────────────────────
Implements spiking neuron models and neural population dynamics
for in-silico simulation of neural tissue under stimulation.

Models implemented:
  • Hodgkin–Huxley (4-ODE biophysical model)
  • Izhikevich (2-variable reduced model with presets)
  • Neural Population (Wilson–Cowan mean-field E-I dynamics)
  • Volume Conductor (point-source quasi-static field approximation)

Mathematical basis from §Mathematical Models & Formalisms:
  State-space: ẋ = f(x, u),  y = h(x)
  Linearized:  x_{k+1} = A x_k + B u_k,  y_k = C x_k

References:
  • Hodgkin & Huxley (1952) — squid giant axon
  • Izhikevich (2003) — simple model of spiking neurons
  • Wilson & Cowan (1972) — excitatory-inhibitory population dynamics
  • §Mathematical Models → Volume conductor: ∇·(σ∇φ) = 0
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Callable, Dict

import numpy as np


# ═══════════════════════════════════════════════════════
# Hodgkin–Huxley Neuron Model
# ═══════════════════════════════════════════════════════

class HodgkinHuxleyNeuron:
    """
    Full Hodgkin–Huxley model with 4 state variables:
      V  — membrane potential (mV)
      m  — Na+ activation gating variable
      h  — Na+ inactivation gating variable
      n  — K+ activation gating variable

    Equations:
      C dV/dt = I_ext - g_Na m³h (V - E_Na) - g_K n⁴ (V - E_K) - g_L (V - E_L)
      dm/dt = α_m(V)(1-m) - β_m(V)m
      dh/dt = α_h(V)(1-h) - β_h(V)h
      dn/dt = α_n(V)(1-n) - β_n(V)n

    Parameters use original HH values (shifted to modern convention:
    resting potential at ~-65 mV instead of 0 mV).
    """

    def __init__(
        self,
        C_m: float = 1.0,       # Membrane capacitance (µF/cm²)
        g_Na: float = 120.0,     # Max Na+ conductance (mS/cm²)
        g_K: float = 36.0,      # Max K+ conductance (mS/cm²)
        g_L: float = 0.3,       # Leak conductance (mS/cm²)
        E_Na: float = 50.0,     # Na+ reversal potential (mV)
        E_K: float = -77.0,     # K+ reversal potential (mV)
        E_L: float = -54.387,   # Leak reversal potential (mV)
    ):
        self.C_m = C_m
        self.g_Na = g_Na
        self.g_K = g_K
        self.g_L = g_L
        self.E_Na = E_Na
        self.E_K = E_K
        self.E_L = E_L

        # State: [V, m, h, n]
        self.V = -65.0
        self.m = 0.05
        self.h = 0.6
        self.n = 0.32

    def reset(self, V: float = -65.0):
        """Reset neuron to resting state."""
        self.V = V
        self.m = self._alpha_m(V) / (self._alpha_m(V) + self._beta_m(V))
        self.h = self._alpha_h(V) / (self._alpha_h(V) + self._beta_h(V))
        self.n = self._alpha_n(V) / (self._alpha_n(V) + self._beta_n(V))

    # — Gating kinetics (rate functions) —

    @staticmethod
    def _alpha_m(V: float) -> float:
        denom = math.exp(-(V + 40.0) / 10.0) - 1.0
        if abs(denom) < 1e-7:
            return 1.0  # L'Hôpital limit
        return 0.1 * (-(V + 40.0)) / denom

    @staticmethod
    def _beta_m(V: float) -> float:
        return 4.0 * math.exp(-(V + 65.0) / 18.0)

    @staticmethod
    def _alpha_h(V: float) -> float:
        return 0.07 * math.exp(-(V + 65.0) / 20.0)

    @staticmethod
    def _beta_h(V: float) -> float:
        return 1.0 / (math.exp(-(V + 35.0) / 10.0) + 1.0)

    @staticmethod
    def _alpha_n(V: float) -> float:
        denom = math.exp(-(V + 55.0) / 10.0) - 1.0
        if abs(denom) < 1e-7:
            return 0.1
        return 0.01 * (-(V + 55.0)) / denom

    @staticmethod
    def _beta_n(V: float) -> float:
        return 0.125 * math.exp(-(V + 65.0) / 80.0)

    # — Ionic currents —

    def _I_Na(self) -> float:
        """Sodium current."""
        return self.g_Na * (self.m ** 3) * self.h * (self.V - self.E_Na)

    def _I_K(self) -> float:
        """Potassium current."""
        return self.g_K * (self.n ** 4) * (self.V - self.E_K)

    def _I_L(self) -> float:
        """Leak current."""
        return self.g_L * (self.V - self.E_L)

    # — Integration —

    def _derivatives(self, V: float, m: float, h: float, n: float,
                     I_ext: float) -> Tuple[float, float, float, float]:
        """Compute dV/dt, dm/dt, dh/dt, dn/dt."""
        I_Na = self.g_Na * (m ** 3) * h * (V - self.E_Na)
        I_K = self.g_K * (n ** 4) * (V - self.E_K)
        I_L = self.g_L * (V - self.E_L)

        dVdt = (I_ext - I_Na - I_K - I_L) / self.C_m
        dmdt = self._alpha_m(V) * (1.0 - m) - self._beta_m(V) * m
        dhdt = self._alpha_h(V) * (1.0 - h) - self._beta_h(V) * h
        dndt = self._alpha_n(V) * (1.0 - n) - self._beta_n(V) * n

        return dVdt, dmdt, dhdt, dndt

    def step(self, dt: float, I_ext: float = 0.0, method: str = "rk4") -> float:
        """
        Advance the model by one time step.

        Args:
            dt: Time step in ms.
            I_ext: External current injection (µA/cm²).
            method: Integration method ('euler' or 'rk4').

        Returns:
            Current membrane potential V (mV).
        """
        if method == "euler":
            dV, dm, dh, dn = self._derivatives(self.V, self.m, self.h, self.n, I_ext)
            self.V += dt * dV
            self.m += dt * dm
            self.h += dt * dh
            self.n += dt * dn
        else:  # RK4
            state = np.array([self.V, self.m, self.h, self.n])

            def f(s):
                return np.array(self._derivatives(s[0], s[1], s[2], s[3], I_ext))

            k1 = f(state)
            k2 = f(state + 0.5 * dt * k1)
            k3 = f(state + 0.5 * dt * k2)
            k4 = f(state + dt * k3)

            state += (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            self.V, self.m, self.h, self.n = state

        # Clamp gating variables to [0, 1]
        self.m = max(0.0, min(1.0, self.m))
        self.h = max(0.0, min(1.0, self.h))
        self.n = max(0.0, min(1.0, self.n))

        return self.V

    def simulate(self, duration_ms: float, dt: float = 0.01,
                 I_ext_fn: Optional[Callable[[float], float]] = None) -> dict:
        """
        Run a full simulation.

        Args:
            duration_ms: Total simulation time (ms).
            dt: Time step (ms). Default 0.01 ms (10 µs).
            I_ext_fn: Function mapping time (ms) → external current (µA/cm²).
                       If None, uses 0 current.

        Returns:
            Dict with 't', 'V', 'm', 'h', 'n', 'spikes' arrays.
        """
        if I_ext_fn is None:
            I_ext_fn = lambda t: 0.0

        steps = int(duration_ms / dt)
        t_arr = np.zeros(steps)
        V_arr = np.zeros(steps)
        m_arr = np.zeros(steps)
        h_arr = np.zeros(steps)
        n_arr = np.zeros(steps)

        spike_times = []
        was_above = False
        spike_threshold = 0.0  # mV

        for i in range(steps):
            t = i * dt
            I_ext = I_ext_fn(t)
            V = self.step(dt, I_ext, method="rk4")

            t_arr[i] = t
            V_arr[i] = V
            m_arr[i] = self.m
            h_arr[i] = self.h
            n_arr[i] = self.n

            # Spike detection (threshold crossing)
            if V > spike_threshold and not was_above:
                spike_times.append(t)
                was_above = True
            elif V < spike_threshold:
                was_above = False

        return {
            "t": t_arr,
            "V": V_arr,
            "m": m_arr,
            "h": h_arr,
            "n": n_arr,
            "spikes": np.array(spike_times),
            "spike_count": len(spike_times),
        }


# ═══════════════════════════════════════════════════════
# Izhikevich Neuron Model
# ═══════════════════════════════════════════════════════

class IzhikevichNeuron:
    """
    Izhikevich (2003) simple model of spiking neurons.

    Two-variable system:
      dv/dt = 0.04v² + 5v + 140 - u + I
      du/dt = a(bv - u)

      if v ≥ 30 mV:  v ← c,  u ← u + d

    Parameters (a, b, c, d) select different spiking patterns:
      Regular Spiking:   a=0.02, b=0.2, c=-65, d=8
      Fast Spiking:      a=0.1,  b=0.2, c=-65, d=2
      Chattering:        a=0.02, b=0.2, c=-50, d=2
      Intrinsic Bursting: a=0.02, b=0.2, c=-55, d=4
    """

    def __init__(self, a: float = 0.02, b: float = 0.2,
                 c: float = -65.0, d: float = 8.0):
        self.a = a
        self.b = b
        self.c = c
        self.d = d
        self.v = c        # membrane potential (mV)
        self.u = b * c    # recovery variable
        self.spike_threshold = 30.0

    @classmethod
    def regular_spiking(cls) -> "IzhikevichNeuron":
        """Create a regular spiking (RS) neuron — most common cortical excitatory."""
        return cls(a=0.02, b=0.2, c=-65.0, d=8.0)

    @classmethod
    def fast_spiking(cls) -> "IzhikevichNeuron":
        """Create a fast spiking (FS) neuron — cortical inhibitory interneuron."""
        return cls(a=0.1, b=0.2, c=-65.0, d=2.0)

    @classmethod
    def chattering(cls) -> "IzhikevichNeuron":
        """Create a chattering (CH) neuron — cortical excitatory, bursting."""
        return cls(a=0.02, b=0.2, c=-50.0, d=2.0)

    @classmethod
    def intrinsic_bursting(cls) -> "IzhikevichNeuron":
        """Create an intrinsically bursting (IB) neuron."""
        return cls(a=0.02, b=0.2, c=-55.0, d=4.0)

    def reset(self):
        """Reset to resting state."""
        self.v = self.c
        self.u = self.b * self.c

    def step(self, dt: float, I_ext: float = 0.0) -> Tuple[float, bool]:
        """
        Advance by one time step.

        Args:
            dt: Time step in ms.
            I_ext: External current (arbitrary units, ~pA scale).

        Returns:
            (v, fired): Current potential and whether a spike occurred.
        """
        fired = False

        # Sub-step for numerical stability (split dt into 0.5 ms chunks)
        n_substeps = max(1, int(dt / 0.5))
        sub_dt = dt / n_substeps

        for _ in range(n_substeps):
            if self.v >= self.spike_threshold:
                self.v = self.c
                self.u += self.d
                fired = True

            dv = (0.04 * self.v ** 2 + 5.0 * self.v + 140.0 - self.u + I_ext)
            du = self.a * (self.b * self.v - self.u)

            self.v += sub_dt * dv
            self.u += sub_dt * du

        return self.v, fired

    def simulate(self, duration_ms: float, dt: float = 0.5,
                 I_ext_fn: Optional[Callable[[float], float]] = None) -> dict:
        """
        Run a full simulation.

        Args:
            duration_ms: Total simulation time (ms).
            dt: Time step (ms). Default 0.5 ms.
            I_ext_fn: Function mapping time → external current.

        Returns:
            Dict with 't', 'v', 'u', 'spikes' arrays.
        """
        if I_ext_fn is None:
            I_ext_fn = lambda t: 0.0

        steps = int(duration_ms / dt)
        t_arr = np.zeros(steps)
        v_arr = np.zeros(steps)
        u_arr = np.zeros(steps)
        spike_times = []

        for i in range(steps):
            t = i * dt
            I_ext = I_ext_fn(t)
            v, fired = self.step(dt, I_ext)

            t_arr[i] = t
            v_arr[i] = v
            u_arr[i] = self.u

            if fired:
                spike_times.append(t)

        return {
            "t": t_arr,
            "v": v_arr,
            "u": u_arr,
            "spikes": np.array(spike_times),
            "spike_count": len(spike_times),
        }


# ═══════════════════════════════════════════════════════
# Neural Population (Wilson–Cowan Mean-Field)
# ═══════════════════════════════════════════════════════

class NeuralPopulation:
    """
    Wilson–Cowan style excitatory-inhibitory (E-I) mean-field model.

    State variables:
      E(t) — excitatory population firing rate
      I(t) — inhibitory population firing rate

    Dynamics:
      τ_E dE/dt = -E + S(w_EE·E - w_EI·I + u_E(t) + P_E)
      τ_I dI/dt = -I + S(w_IE·E - w_II·I + u_I(t) + P_I)

    where S(x) = 1 / (1 + exp(-α(x - θ))) is a sigmoid.

    State-space form: ẋ = f(x, u),  y = h(x)
    where x = [E, I]ᵀ, u = [u_E, u_I]ᵀ, y = E (excitatory rate as output).
    """

    def __init__(
        self,
        tau_E: float = 10.0,     # Excitatory time constant (ms)
        tau_I: float = 20.0,     # Inhibitory time constant (ms)
        w_EE: float = 16.0,      # E→E connection weight
        w_EI: float = 12.0,      # I→E connection weight
        w_IE: float = 15.0,      # E→I connection weight
        w_II: float = 3.0,       # I→I connection weight
        P_E: float = 1.0,        # External input to E
        P_I: float = 0.5,        # External input to I
        alpha: float = 1.3,      # Sigmoid steepness
        theta: float = 4.0,      # Sigmoid threshold
    ):
        self.tau_E = tau_E
        self.tau_I = tau_I
        self.w_EE = w_EE
        self.w_EI = w_EI
        self.w_IE = w_IE
        self.w_II = w_II
        self.P_E = P_E
        self.P_I = P_I
        self.alpha = alpha
        self.theta = theta

        # State
        self.E = 0.1  # excitatory rate
        self.I = 0.1  # inhibitory rate

    def reset(self):
        """Reset to low-activity state."""
        self.E = 0.1
        self.I = 0.1

    def _sigmoid(self, x: float) -> float:
        """Activation function S(x)."""
        arg = -self.alpha * (x - self.theta)
        # Numerical stability
        if arg > 500:
            return 0.0
        elif arg < -500:
            return 1.0
        return 1.0 / (1.0 + math.exp(arg))

    def step(self, dt: float, u_E: float = 0.0, u_I: float = 0.0) -> Tuple[float, float]:
        """
        Advance by one time step.

        Args:
            dt: Time step in ms.
            u_E: External stimulation input to excitatory population.
            u_I: External stimulation input to inhibitory population.

        Returns:
            (E, I): Current firing rates.
        """
        input_E = self.w_EE * self.E - self.w_EI * self.I + self.P_E + u_E
        input_I = self.w_IE * self.E - self.w_II * self.I + self.P_I + u_I

        dE = (-self.E + self._sigmoid(input_E)) / self.tau_E
        dI = (-self.I + self._sigmoid(input_I)) / self.tau_I

        self.E += dt * dE
        self.I += dt * dI

        # Clamp to [0, 1]
        self.E = max(0.0, min(1.0, self.E))
        self.I = max(0.0, min(1.0, self.I))

        return self.E, self.I

    def get_state(self) -> np.ndarray:
        """Get state vector x = [E, I]."""
        return np.array([self.E, self.I])

    def get_output(self) -> float:
        """Output y = E (excitatory rate as observable biomarker)."""
        return self.E

    def get_state_matrices(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Linearize around current operating point and return
        state-space matrices (A, B, C).

        x_{k+1} ≈ A x_k + B u_k
        y_k = C x_k

        Uses numerical Jacobian at current (E, I).
        """
        eps = 1e-5
        x0 = np.array([self.E, self.I])

        # Save state
        E0, I0 = self.E, self.I

        # Numerical Jacobian for A (∂f/∂x)
        A = np.zeros((2, 2))
        for j in range(2):
            # Perturb state j
            xp = x0.copy()
            xp[j] += eps
            self.E, self.I = xp
            fp = self._f_vec(0.0, 0.0)

            xm = x0.copy()
            xm[j] -= eps
            self.E, self.I = xm
            fm = self._f_vec(0.0, 0.0)

            A[:, j] = (fp - fm) / (2.0 * eps)

        # Numerical Jacobian for B (∂f/∂u)
        self.E, self.I = E0, I0
        B = np.zeros((2, 2))
        for j in range(2):
            u_p = [0.0, 0.0]
            u_m = [0.0, 0.0]
            u_p[j] = eps
            u_m[j] = -eps
            fp = self._f_vec(u_p[0], u_p[1])
            fm = self._f_vec(u_m[0], u_m[1])
            B[:, j] = (fp - fm) / (2.0 * eps)

        # Restore state
        self.E, self.I = E0, I0

        # Output matrix: y = E = [1, 0] x
        C = np.array([[1.0, 0.0]])

        return A, B, C

    def _f_vec(self, u_E: float, u_I: float) -> np.ndarray:
        """Compute state derivative as numpy array."""
        input_E = self.w_EE * self.E - self.w_EI * self.I + self.P_E + u_E
        input_I = self.w_IE * self.E - self.w_II * self.I + self.P_I + u_I

        dE = (-self.E + self._sigmoid(input_E)) / self.tau_E
        dI = (-self.I + self._sigmoid(input_I)) / self.tau_I
        return np.array([dE, dI])

    def simulate(self, duration_ms: float, dt: float = 0.5,
                 u_E_fn: Optional[Callable[[float], float]] = None,
                 u_I_fn: Optional[Callable[[float], float]] = None) -> dict:
        """Run a full simulation of the population model."""
        if u_E_fn is None:
            u_E_fn = lambda t: 0.0
        if u_I_fn is None:
            u_I_fn = lambda t: 0.0

        steps = int(duration_ms / dt)
        t_arr = np.zeros(steps)
        E_arr = np.zeros(steps)
        I_arr = np.zeros(steps)

        for i in range(steps):
            t = i * dt
            E, I = self.step(dt, u_E_fn(t), u_I_fn(t))
            t_arr[i] = t
            E_arr[i] = E
            I_arr[i] = I

        return {
            "t": t_arr,
            "E": E_arr,
            "I": I_arr,
        }


# ═══════════════════════════════════════════════════════
# Volume Conductor (Point-Source Approximation)
# ═══════════════════════════════════════════════════════

class VolumeConductor:
    """
    Simplified quasi-static volume conductor model.

    Uses point-source approximation to compute electric potential φ:
      φ(r) = I / (4π σ |r - r_electrode|)

    where σ is tissue conductivity (S/m) and I is source current (mA).

    This is a simplified analytical model. The interface is designed
    for future replacement with FEniCS/SALOME FEM solvers (as in OSS-DBS).

    Reference: §Mathematical Models → ∇·(σ∇φ) = 0
    """

    def __init__(self, sigma: float = 0.3):
        """
        Args:
            sigma: Isotropic tissue conductivity in S/m.
                   Brain grey matter ≈ 0.3 S/m.
        """
        self.sigma = sigma

    def compute_potential(
        self,
        electrode_pos: Tuple[float, float, float],
        current_mA: float,
        eval_points: np.ndarray,
    ) -> np.ndarray:
        """
        Compute electric potential at evaluation points due to a
        point-source electrode.

        Args:
            electrode_pos: (x, y, z) position of electrode (mm).
            current_mA: Source current in mA.
            eval_points: Array of shape (N, 3) — points to evaluate (mm).

        Returns:
            Array of shape (N,) — potential in mV at each point.
        """
        r_elec = np.array(electrode_pos)
        # Distance from electrode to each evaluation point (in mm)
        distances = np.linalg.norm(eval_points - r_elec, axis=1)
        # Avoid division by zero
        distances = np.maximum(distances, 0.01)  # 10 µm minimum

        # Convert mm to m for SI calculation: d_m = d_mm * 1e-3
        # I in mA = I * 1e-3 A
        # φ = I / (4π σ r) in V → convert to mV
        phi_mV = (current_mA * 1e-3) / (4.0 * math.pi * self.sigma * distances * 1e-3) * 1e3

        return phi_mV

    def compute_field(
        self,
        electrode_configs: list,
        eval_points: np.ndarray,
        currents_mA: Optional[List[float]] = None,
    ) -> np.ndarray:
        """
        Compute total electric potential from multiple electrodes
        (superposition of point sources).

        Args:
            electrode_configs: List of ElectrodeConfig objects.
            eval_points: Array of shape (N, 3).
            currents_mA: Current for each electrode. If None, uses 1 mA each.

        Returns:
            Array of shape (N,) — total potential in mV.
        """
        if currents_mA is None:
            currents_mA = [1.0] * len(electrode_configs)

        phi_total = np.zeros(len(eval_points))
        for config, I in zip(electrode_configs, currents_mA):
            phi_total += self.compute_potential(config.position, I, eval_points)

        return phi_total

    def compute_electric_field_magnitude(
        self,
        electrode_pos: Tuple[float, float, float],
        current_mA: float,
        eval_points: np.ndarray,
    ) -> np.ndarray:
        """
        Compute |E| = |∇φ| at evaluation points.

        For a point source: |E| = I / (4π σ r²)

        Returns:
            Array of shape (N,) — electric field magnitude in V/m.
        """
        r_elec = np.array(electrode_pos)
        distances = np.linalg.norm(eval_points - r_elec, axis=1)
        distances = np.maximum(distances, 0.01)  # mm

        # |E| = I / (4π σ r²) in V/m
        E_mag = (current_mA * 1e-3) / (4.0 * math.pi * self.sigma * (distances * 1e-3) ** 2)

        return E_mag
