"""
Stimulation Engine — Feedback Control Algorithms
─────────────────────────────────────────────────
Implements control strategies from Table 2 of the research:

  • PID Controller — classical proportional-integral-derivative
  • LQR Controller — linear-quadratic regulator (optimal state feedback)
  • MPC Controller — model predictive control with constraints
  • Adaptive Filter Controller — recursive Kalman-based estimation
  • RL Controller Stub — reinforcement learning placeholder

All controllers follow a common interface:
  compute_action(measurement, setpoint) → control_output

Safety bounds (output clamping) are handled by SafetyWatchdog,
but controllers also implement internal anti-windup and saturation.

References:
  • §Control Algorithms (Table 2)
  • §Mathematical Models → cost J = ∫[y'Qy + u'Ru]dt
  • Coventry et al. (2025) — deep RL for adaptive DBS
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, Tuple, Dict

import numpy as np


# ═══════════════════════════════════════════════════════
# Base Controller Interface
# ═══════════════════════════════════════════════════════

class BaseController(ABC):
    """
    Abstract base class for all feedback controllers.

    Interface contract:
      - compute_action(measurement, setpoint) → control output u
      - reset() → clear internal state
      - get_info() → diagnostic dict
    """

    @abstractmethod
    def compute_action(self, measurement: float, setpoint: float) -> float:
        """
        Compute the control action.

        Args:
            measurement: Current biomarker value (y).
            setpoint: Desired biomarker value (y_ref).

        Returns:
            Control output u (stimulation intensity, typically in mA or
            normalized units).
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """Reset controller internal state."""
        ...

    def get_info(self) -> Dict[str, float]:
        """Return diagnostic information about controller state."""
        return {}


# ═══════════════════════════════════════════════════════
# PID Controller
# ═══════════════════════════════════════════════════════

class PIDController(BaseController):
    """
    Proportional–Integral–Derivative controller with:
      - Anti-windup (integral clamping)
      - Derivative filtering (low-pass on D term)
      - Output saturation

    Transfer function (continuous):
      u(t) = Kp·e(t) + Ki·∫e(τ)dτ + Kd·de/dt

    Discrete (with anti-windup):
      integral += e * dt  (clamped to [-windup_limit, windup_limit])
      derivative = α * prev_derivative + (1-α) * (e - prev_e) / dt
      u = Kp*e + Ki*integral + Kd*derivative
      u = clamp(u, output_min, output_max)
    """

    def __init__(
        self,
        Kp: float = 1.0,
        Ki: float = 0.1,
        Kd: float = 0.01,
        dt: float = 0.01,
        output_min: float = 0.0,
        output_max: float = 10.0,
        windup_limit: float = 100.0,
        derivative_filter_alpha: float = 0.1,
    ):
        self.Kp = Kp
        self.Ki = Ki
        self.Kd = Kd
        self.dt = dt
        self.output_min = output_min
        self.output_max = output_max
        self.windup_limit = windup_limit
        self.alpha = derivative_filter_alpha

        # Internal state
        self._integral = 0.0
        self._prev_error = 0.0
        self._prev_derivative = 0.0
        self._last_output = 0.0

    def set_gains(self, Kp: float, Ki: float, Kd: float) -> None:
        """Update PID gains."""
        self.Kp = Kp
        self.Ki = Ki
        self.Kd = Kd

    def reset(self) -> None:
        """Reset integral, derivative, and error history."""
        self._integral = 0.0
        self._prev_error = 0.0
        self._prev_derivative = 0.0
        self._last_output = 0.0

    def compute_action(self, measurement: float, setpoint: float) -> float:
        """Compute PID control output."""
        error = setpoint - measurement

        # Proportional
        P = self.Kp * error

        # Integral with anti-windup
        self._integral += error * self.dt
        self._integral = np.clip(
            self._integral, -self.windup_limit, self.windup_limit
        )
        I = self.Ki * self._integral

        # Derivative with low-pass filter
        if self.dt > 0:
            raw_derivative = (error - self._prev_error) / self.dt
        else:
            raw_derivative = 0.0
        filtered_derivative = (
            self.alpha * self._prev_derivative
            + (1.0 - self.alpha) * raw_derivative
        )
        D = self.Kd * filtered_derivative

        # Total output
        output = P + I + D

        # Saturation
        output = float(np.clip(output, self.output_min, self.output_max))

        # Update state
        self._prev_error = error
        self._prev_derivative = filtered_derivative
        self._last_output = output

        return output

    def get_info(self) -> Dict[str, float]:
        return {
            "Kp": self.Kp,
            "Ki": self.Ki,
            "Kd": self.Kd,
            "integral": self._integral,
            "prev_error": self._prev_error,
            "last_output": self._last_output,
        }


# ═══════════════════════════════════════════════════════
# LQR Controller
# ═══════════════════════════════════════════════════════

class LQRController(BaseController):
    """
    Linear–Quadratic Regulator (LQR) for optimal state feedback.

    Minimizes cost: J = ∫₀^∞ [x'Qx + u'Ru] dt

    Solves the continuous-time algebraic Riccati equation (CARE):
      A'P + PA - PBR⁻¹B'P + Q = 0

    Optimal gain: K = R⁻¹B'P
    Control law:  u = -K x

    For SISO biomarker control, the "state" can be [error, integral_error]
    or derived from the neural model's linearized state matrices.
    """

    def __init__(
        self,
        A: Optional[np.ndarray] = None,
        B: Optional[np.ndarray] = None,
        Q: Optional[np.ndarray] = None,
        R: Optional[np.ndarray] = None,
        output_min: float = 0.0,
        output_max: float = 10.0,
    ):
        """
        Args:
            A: State matrix (n×n).
            B: Input matrix (n×m).
            Q: State cost matrix (n×n). Higher = penalize state deviation more.
            R: Input cost matrix (m×m). Higher = penalize large inputs more.
        """
        self.output_min = output_min
        self.output_max = output_max

        # Default: simple 2-state integrator system [error, integral]
        if A is None:
            A = np.array([[0.0, 0.0], [1.0, 0.0]])
        if B is None:
            B = np.array([[1.0], [0.0]])
        if Q is None:
            Q = np.diag([10.0, 1.0])
        if R is None:
            R = np.array([[1.0]])

        self.A = A
        self.B = B
        self.Q = Q
        self.R = R

        # Compute optimal gain
        self.K = self._solve_lqr()
        self._state = np.zeros(A.shape[0])
        self._last_output = 0.0

    def _solve_lqr(self) -> np.ndarray:
        """
        Solve the CARE and compute optimal gain K.
        Uses scipy if available, otherwise iterative method.
        """
        try:
            from scipy.linalg import solve_continuous_are
            P = solve_continuous_are(self.A, self.B, self.Q, self.R)
            K = np.linalg.solve(self.R, self.B.T @ P)
            return K
        except ImportError:
            # Fallback: iterative Riccati via discrete approximation
            return self._solve_lqr_iterative()

    def _solve_lqr_iterative(self, dt: float = 0.001, max_iter: int = 10000) -> np.ndarray:
        """
        Iterative DARE solver as fallback when scipy is unavailable.
        Discretizes the system and iterates the Riccati equation.
        """
        n = self.A.shape[0]
        # Discretize: Ad = I + A*dt, Bd = B*dt
        Ad = np.eye(n) + self.A * dt
        Bd = self.B * dt
        Qd = self.Q * dt
        Rd = self.R * dt

        P = np.eye(n) * 10.0  # initial guess

        for _ in range(max_iter):
            # P_new = Ad' P Ad - Ad' P Bd (Rd + Bd' P Bd)^-1 Bd' P Ad + Qd
            S = Rd + Bd.T @ P @ Bd
            K_temp = np.linalg.solve(S, Bd.T @ P @ Ad)
            P_new = Ad.T @ P @ Ad - Ad.T @ P @ Bd @ K_temp + Qd

            if np.max(np.abs(P_new - P)) < 1e-10:
                break
            P = P_new

        K = np.linalg.solve(Rd + Bd.T @ P @ Bd, Bd.T @ P @ Ad)
        return K

    def update_model(self, A: np.ndarray, B: np.ndarray) -> None:
        """Update system model and recompute gain."""
        self.A = A
        self.B = B
        self.K = self._solve_lqr()

    def reset(self) -> None:
        self._state = np.zeros(self.A.shape[0])
        self._last_output = 0.0

    def compute_action(self, measurement: float, setpoint: float) -> float:
        """
        Compute LQR control: u = -K x.

        State is constructed as [error, integrated_error].
        """
        error = setpoint - measurement

        # Update internal state: x = [error, integral_of_error]
        self._state[0] = error
        if len(self._state) > 1:
            self._state[1] += error * 0.01  # approximate integral

        # Control law
        u = -self.K @ self._state
        output = float(np.clip(u.item() if u.size == 1 else u[0], self.output_min, self.output_max))

        self._last_output = output
        return output

    def get_info(self) -> Dict[str, float]:
        return {
            "gain_norm": float(np.linalg.norm(self.K)),
            "state_norm": float(np.linalg.norm(self._state)),
            "last_output": self._last_output,
        }


# ═══════════════════════════════════════════════════════
# MPC Controller (Simplified)
# ═══════════════════════════════════════════════════════

class MPCController(BaseController):
    """
    Simplified Model Predictive Controller.

    Optimizes over a finite prediction horizon N:
      min Σ_{k=0}^{N-1} [||y_k - r||²_Q + ||u_k||²_R]

    Subject to:
      x_{k+1} = A x_k + B u_k
      u_min ≤ u_k ≤ u_max

    Uses a simple quadratic programming approach (no external solver
    dependency — solves analytically for the unconstrained case,
    then projects onto constraints).
    """

    def __init__(
        self,
        A: Optional[np.ndarray] = None,
        B: Optional[np.ndarray] = None,
        C: Optional[np.ndarray] = None,
        horizon: int = 10,
        Q_weight: float = 10.0,
        R_weight: float = 1.0,
        output_min: float = 0.0,
        output_max: float = 10.0,
        dt: float = 0.01,
    ):
        self.horizon = horizon
        self.Q_weight = Q_weight
        self.R_weight = R_weight
        self.output_min = output_min
        self.output_max = output_max
        self.dt = dt

        # Default: simple first-order system
        if A is None:
            A = np.array([[0.95]])
        if B is None:
            B = np.array([[0.1]])
        if C is None:
            C = np.array([[1.0]])

        self.A = A
        self.B = B
        self.C = C

        self._state = np.zeros(A.shape[0])
        self._last_output = 0.0

    def reset(self) -> None:
        self._state = np.zeros(self.A.shape[0])
        self._last_output = 0.0

    def compute_action(self, measurement: float, setpoint: float) -> float:
        """
        Compute MPC action using receding horizon optimization.

        Builds prediction matrices and solves for optimal control sequence,
        then applies only the first action (receding horizon principle).
        """
        n = self.A.shape[0]
        m = self.B.shape[1]
        N = self.horizon

        # Estimate current state from measurement
        self._state[0] = measurement

        # Build prediction matrices
        # Predicted output: Y = Psi * x0 + Theta * U
        # where Psi stacks C*A^k, Theta is lower-triangular with C*A^(k-j-1)*B

        Psi = np.zeros((N, n))
        Theta = np.zeros((N, N * m))

        Ak = np.eye(n)
        for k in range(N):
            Ak = Ak @ self.A if k > 0 else self.A
            Psi[k, :] = (self.C @ Ak).flatten()

            for j in range(k + 1):
                power = k - j
                Apow = np.linalg.matrix_power(self.A, power)
                Theta[k, j * m:(j + 1) * m] = (self.C @ Apow @ self.B).flatten()

        # Reference vector
        R_vec = np.full(N, setpoint)

        # Cost: min ||Y - R||²_Q + ||U||²_R
        # = min (Psi*x + Theta*U - R)'Q(Psi*x + Theta*U - R) + U'R_mat*U
        Q_mat = np.eye(N) * self.Q_weight
        R_mat = np.eye(N * m) * self.R_weight

        # Optimal U (unconstrained): U* = (Theta'Q Theta + R)^{-1} Theta'Q (R - Psi x)
        H = Theta.T @ Q_mat @ Theta + R_mat
        f = Theta.T @ Q_mat @ (R_vec - Psi @ self._state)

        try:
            U_star = np.linalg.solve(H, f)
        except np.linalg.LinAlgError:
            U_star = np.zeros(N * m)

        # Apply constraints (projection)
        U_star = np.clip(U_star, self.output_min, self.output_max)

        # Receding horizon: take only the first action
        output = float(U_star[0])
        self._last_output = output

        return output

    def get_info(self) -> Dict[str, float]:
        return {
            "horizon": self.horizon,
            "state_0": float(self._state[0]) if len(self._state) > 0 else 0.0,
            "last_output": self._last_output,
        }


# ═══════════════════════════════════════════════════════
# Adaptive Filter Controller (Kalman-Based)
# ═══════════════════════════════════════════════════════

class AdaptiveFilterController(BaseController):
    """
    Recursive least-squares / Kalman-filter-based adaptive controller.

    Online estimation of the plant model parameters + control:
      1. Estimate plant: y_k ≈ θ' φ_k  (where θ are parameters, φ features)
      2. Update θ via recursive least squares (RLS)
      3. Compute control: u = (setpoint - offset) / gain_estimate

    This adapts to slowly changing brain dynamics (non-stationarity).
    """

    def __init__(
        self,
        forgetting_factor: float = 0.98,
        initial_gain: float = 1.0,
        initial_offset: float = 0.0,
        output_min: float = 0.0,
        output_max: float = 10.0,
    ):
        self.lam = forgetting_factor
        self.output_min = output_min
        self.output_max = output_max

        # Estimated plant model: y = gain * u + offset
        self._gain = initial_gain
        self._offset = initial_offset

        # RLS state
        self._P = np.eye(2) * 100.0  # covariance matrix (2 params: gain, offset)
        self._theta = np.array([initial_gain, initial_offset])  # parameter vector

        self._prev_u = 0.0
        self._last_output = 0.0

    def reset(self) -> None:
        self._P = np.eye(2) * 100.0
        self._theta = np.array([self._gain, self._offset])
        self._prev_u = 0.0
        self._last_output = 0.0

    def compute_action(self, measurement: float, setpoint: float) -> float:
        """
        1. Update plant estimate using previous (u, y) pair.
        2. Compute control based on estimated model.
        """
        # Feature vector: φ = [u_prev, 1]
        phi = np.array([self._prev_u, 1.0])

        # RLS update: θ ← θ + K (y - φ'θ)
        predicted = phi @ self._theta
        error = measurement - predicted

        # Kalman gain
        denom = self.lam + phi @ self._P @ phi
        if abs(denom) > 1e-10:
            K = (self._P @ phi) / denom
            self._theta += K * error
            self._P = (self._P - np.outer(K, phi @ self._P)) / self.lam
        else:
            # Reset if covariance becomes degenerate
            self._P = np.eye(2) * 100.0

        # Extract estimated gain and offset
        self._gain = self._theta[0]
        self._offset = self._theta[1]

        # Compute control: u = (setpoint - offset) / gain
        if abs(self._gain) > 1e-6:
            u = (setpoint - self._offset) / self._gain
        else:
            u = self._last_output  # hold previous if gain is zero

        output = float(np.clip(u, self.output_min, self.output_max))
        self._prev_u = output
        self._last_output = output

        return output

    def get_info(self) -> Dict[str, float]:
        return {
            "estimated_gain": self._gain,
            "estimated_offset": self._offset,
            "last_output": self._last_output,
        }


# ═══════════════════════════════════════════════════════
# RL Controller Stub (Tabular Q-Learning Demo)
# ═══════════════════════════════════════════════════════

class RLControllerStub(BaseController):
    """
    Reinforcement Learning controller placeholder.

    Implements a simple tabular Q-learning agent on a discretized
    state-action space for demonstration purposes.

    In production, this would be replaced with a deep RL agent
    (e.g. PPO, SAC) trained on neural dynamics, as in
    Coventry et al. (2025) for adaptive DBS.

    State: discretized error (setpoint - measurement)
    Action: discretized stimulation level
    Reward: -|error|  (minimize deviation from setpoint)
    """

    def __init__(
        self,
        n_states: int = 20,
        n_actions: int = 10,
        learning_rate: float = 0.1,
        discount: float = 0.95,
        epsilon: float = 0.1,
        state_range: Tuple[float, float] = (-10.0, 10.0),
        action_range: Tuple[float, float] = (0.0, 10.0),
    ):
        self.n_states = n_states
        self.n_actions = n_actions
        self.lr = learning_rate
        self.gamma = discount
        self.epsilon = epsilon
        self.state_range = state_range
        self.action_range = action_range

        # Q-table
        self.Q = np.zeros((n_states, n_actions))

        # Action space
        self._actions = np.linspace(action_range[0], action_range[1], n_actions)

        # State
        self._prev_state_idx = 0
        self._prev_action_idx = 0
        self._last_output = 0.0
        self._step_count = 0

    def _discretize_state(self, error: float) -> int:
        """Map continuous error to discrete state index."""
        lo, hi = self.state_range
        idx = int((error - lo) / (hi - lo) * (self.n_states - 1))
        return max(0, min(self.n_states - 1, idx))

    def reset(self) -> None:
        self._prev_state_idx = 0
        self._prev_action_idx = 0
        self._last_output = 0.0
        self._step_count = 0

    def compute_action(self, measurement: float, setpoint: float) -> float:
        """
        Q-learning step:
          1. Observe reward from previous action
          2. Update Q-table
          3. Select next action (ε-greedy)
        """
        error = setpoint - measurement
        state_idx = self._discretize_state(error)

        # Reward: negative absolute error (want to minimize error)
        reward = -abs(error)

        # Q-update (only after first step)
        if self._step_count > 0:
            best_next = np.max(self.Q[state_idx])
            td_target = reward + self.gamma * best_next
            td_error = td_target - self.Q[self._prev_state_idx, self._prev_action_idx]
            self.Q[self._prev_state_idx, self._prev_action_idx] += self.lr * td_error

        # ε-greedy action selection
        if np.random.random() < self.epsilon:
            action_idx = np.random.randint(self.n_actions)
        else:
            action_idx = int(np.argmax(self.Q[state_idx]))

        output = float(self._actions[action_idx])

        # Store for next update
        self._prev_state_idx = state_idx
        self._prev_action_idx = action_idx
        self._last_output = output
        self._step_count += 1

        return output

    def get_info(self) -> Dict[str, float]:
        return {
            "step_count": self._step_count,
            "epsilon": self.epsilon,
            "q_table_mean": float(np.mean(self.Q)),
            "q_table_max": float(np.max(self.Q)),
            "last_output": self._last_output,
        }


# ═══════════════════════════════════════════════════════
# Controller Factory
# ═══════════════════════════════════════════════════════

def create_controller(controller_type: str, **kwargs) -> BaseController:
    """
    Factory function to instantiate a controller by type name.

    Args:
        controller_type: One of 'pid', 'lqr', 'mpc', 'adaptive_filter', 'reinforcement_learning'.
        **kwargs: Controller-specific parameters.

    Returns:
        Instantiated controller.
    """
    controllers = {
        "pid": PIDController,
        "lqr": LQRController,
        "mpc": MPCController,
        "adaptive_filter": AdaptiveFilterController,
        "reinforcement_learning": RLControllerStub,
    }

    cls = controllers.get(controller_type)
    if cls is None:
        raise ValueError(
            f"Unknown controller type '{controller_type}'. "
            f"Available: {list(controllers.keys())}"
        )

    return cls(**kwargs)
