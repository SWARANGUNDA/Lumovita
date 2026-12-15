"""Baseline & Reactive Thermal Control Strategies for LUMOVITA V3.0 Phase 2B.

Implements strategies 1-3 alongside unified control action dataclass:
1. PassiveThermalController: Zero fan cooling (u_fan = 0.0) up to thermal cutoff.
2. ConstantActiveThermalController: Constant max fan cooling (u_fan = 1.0).
3. ReactiveThresholdThermalController: Hysteresis fan duty (35-39 C) + reactive
   proportional LED current foldback near configured heatsink/junction limits.
"""

from dataclasses import dataclass
import time
from typing import Dict, Any
import numpy as np

from .config_loader import val


@dataclass
class ThermalControlAction:
    """Standardized output action emitted at each control tick."""
    i_led_a: float
    fan_speed_frac: float
    should_terminate: bool
    termination_reason: str
    pred_t_j_next_c: float
    pred_t_hs_next_c: float
    pred_t_air_next_c: float
    pred_t_hs_horizon_max_c: float
    solver_status: str
    used_fallback: bool
    solve_time_ms: float


class BaseThermalController:
    """Shared hardware constraints and causal telemetry state bounds."""

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        p2b = params["phase2b"]
        p2a = params["phase2a"]

        self.t_hs_limit_c = val(p2b, "t_hs_limit_c")
        self.t_j_limit_c = val(p2b, "t_j_limit_c")
        self.t_air_limit_c = val(p2b, "t_air_limit_c")
        self.u_fan_min_active = val(p2b, "fan_speed_active_min_frac")
        self.ctrl_min_frac = val(p2a, "ctrl_min_dim_fraction")

    def compute_action(
        self,
        t_j_obs_c: float,
        t_hs_obs_c: float,
        t_air_obs_c: float,
        t_amb_obs_c: float,
        i_des_a: float,
        i_min_a: float,
        i_max_a: float,
        v_batt_v: float,
        mode: str = "mode1",
        dt_s: float = 1.0,
    ) -> ThermalControlAction:
        raise NotImplementedError


class PassiveThermalController(BaseThermalController):
    """Strategy 1: Pure passive natural convection (fan permanently OFF)."""

    def compute_action(
        self,
        t_j_obs_c: float,
        t_hs_obs_c: float,
        t_air_obs_c: float,
        t_amb_obs_c: float,
        i_des_a: float,
        i_min_a: float,
        i_max_a: float,
        v_batt_v: float,
        mode: str = "mode1",
        dt_s: float = 1.0,
    ) -> ThermalControlAction:
        t0 = time.perf_counter()
        i_cmd = float(np.clip(i_des_a, min(i_min_a, i_max_a), i_max_a))
        terminate = (
            (t_hs_obs_c >= self.t_hs_limit_c)
            or (t_j_obs_c >= self.t_j_limit_c)
            or (t_air_obs_c >= self.t_air_limit_c)
        )
        reason = "INFEASIBLE_THERMAL_LIMIT" if terminate else "OK"
        return ThermalControlAction(
            i_led_a=0.0 if terminate else i_cmd,
            fan_speed_frac=0.0,
            should_terminate=bool(terminate),
            termination_reason=reason,
            pred_t_j_next_c=t_j_obs_c,
            pred_t_hs_next_c=t_hs_obs_c,
            pred_t_air_next_c=t_air_obs_c,
            pred_t_hs_horizon_max_c=t_hs_obs_c,
            solver_status="PASSIVE_FIXED",
            used_fallback=False,
            solve_time_ms=(time.perf_counter() - t0) * 1000.0,
        )


class ConstantActiveThermalController(BaseThermalController):
    """Strategy 2: Continuous 100% fan speed regardless of thermal margin."""

    def compute_action(
        self,
        t_j_obs_c: float,
        t_hs_obs_c: float,
        t_air_obs_c: float,
        t_amb_obs_c: float,
        i_des_a: float,
        i_min_a: float,
        i_max_a: float,
        v_batt_v: float,
        mode: str = "mode1",
        dt_s: float = 1.0,
    ) -> ThermalControlAction:
        t0 = time.perf_counter()
        i_cmd = float(np.clip(i_des_a, min(i_min_a, i_max_a), i_max_a))
        terminate = (
            (t_hs_obs_c >= self.t_hs_limit_c)
            or (t_j_obs_c >= self.t_j_limit_c)
            or (t_air_obs_c >= self.t_air_limit_c)
        )
        reason = "INFEASIBLE_THERMAL_LIMIT" if terminate else "OK"
        return ThermalControlAction(
            i_led_a=0.0 if terminate else i_cmd,
            fan_speed_frac=0.0 if terminate else 1.0,
            should_terminate=bool(terminate),
            termination_reason=reason,
            pred_t_j_next_c=t_j_obs_c,
            pred_t_hs_next_c=t_hs_obs_c,
            pred_t_air_next_c=t_air_obs_c,
            pred_t_hs_horizon_max_c=t_hs_obs_c,
            solver_status="CONSTANT_ACTIVE",
            used_fallback=False,
            solve_time_ms=(time.perf_counter() - t0) * 1000.0,
        )


class ReactiveThresholdThermalController(BaseThermalController):
    """
    Strategy 3: Reactive hysteresis fan scheduling + threshold proportional current foldback.
    - Turns fan ON at T_hs >= 35.0 C (latches ON until T_hs <= 33.0 C).
    - Scales PWM duty linearly from u_fan_min (35.0 C) to 1.0 (39.0 C).
    - Proportionally folds LED current down above 39.0 C toward i_min_a at 41.0 C.
    """

    def __init__(self, params: Dict[str, Any]):
        super().__init__(params)
        self.fan_latched_on = False
        self.t_on_c = 35.0
        self.t_off_c = 33.0
        self.t_fan_full_c = 39.0
        self.t_fold_start_c = self.t_hs_limit_c - 2.0

    def reset(self) -> None:
        self.fan_latched_on = False

    def compute_action(
        self,
        t_j_obs_c: float,
        t_hs_obs_c: float,
        t_air_obs_c: float,
        t_amb_obs_c: float,
        i_des_a: float,
        i_min_a: float,
        i_max_a: float,
        v_batt_v: float,
        mode: str = "mode1",
        dt_s: float = 1.0,
    ) -> ThermalControlAction:
        t0 = time.perf_counter()

        terminate = (
            (t_hs_obs_c >= self.t_hs_limit_c)
            or (t_j_obs_c >= self.t_j_limit_c)
            or (t_air_obs_c >= self.t_air_limit_c)
        )
        if terminate:
            return ThermalControlAction(
                i_led_a=0.0,
                fan_speed_frac=0.0,
                should_terminate=True,
                termination_reason="INFEASIBLE_THERMAL_LIMIT",
                pred_t_j_next_c=t_j_obs_c,
                pred_t_hs_next_c=t_hs_obs_c,
                pred_t_air_next_c=t_air_obs_c,
                pred_t_hs_horizon_max_c=t_hs_obs_c,
                solver_status="REACTIVE_SHUTDOWN",
                used_fallback=False,
                solve_time_ms=(time.perf_counter() - t0) * 1000.0,
            )

        # Hysteresis fan state
        if t_hs_obs_c >= self.t_on_c or t_air_obs_c >= (self.t_air_limit_c - 6.0):
            self.fan_latched_on = True
        elif t_hs_obs_c <= self.t_off_c and t_air_obs_c <= (self.t_air_limit_c - 8.0):
            self.fan_latched_on = False

        if self.fan_latched_on:
            frac = np.clip((t_hs_obs_c - self.t_on_c) / max(self.t_fan_full_c - self.t_on_c, 0.5), 0.0, 1.0)
            u_fan = float(self.u_fan_min_active + (1.0 - self.u_fan_min_active) * frac)
        else:
            u_fan = 0.0

        # Reactive current foldback
        i_cmd = float(np.clip(i_des_a, min(i_min_a, i_max_a), i_max_a))
        if t_hs_obs_c > self.t_fold_start_c:
            rem = np.clip((self.t_hs_limit_c - t_hs_obs_c) / max(self.t_hs_limit_c - self.t_fold_start_c, 0.5), 0.0, 1.0)
            i_fold = i_min_a + rem * (i_max_a - i_min_a)
            i_cmd = min(i_cmd, float(i_fold))

        return ThermalControlAction(
            i_led_a=i_cmd,
            fan_speed_frac=u_fan,
            should_terminate=False,
            termination_reason="OK",
            pred_t_j_next_c=t_j_obs_c,
            pred_t_hs_next_c=t_hs_obs_c,
            pred_t_air_next_c=t_air_obs_c,
            pred_t_hs_horizon_max_c=t_hs_obs_c,
            solver_status="REACTIVE_HYSTERESIS",
            used_fallback=False,
            solve_time_ms=(time.perf_counter() - t0) * 1000.0,
        )
