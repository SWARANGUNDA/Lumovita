"""Model Predictive Thermal Controller for LUMOVITA V3.0 Phase 2B.

Uses causal observed temperatures (zero peeking into future disturbances) and the
controller's nominal 3-node thermal + electro-optical model over prediction horizon H_p
to jointly optimize LED drive current and variable fan PWM duty via SciPy SLSQP,
with an automatic deterministic fallback shield whenever the optimizer fails or stalls.

Strictly physics-based receding-horizon optimization (no ML/AI claims).
"""

import time
from typing import Dict, Any, Tuple
import numpy as np
from scipy.optimize import minimize

from .config_loader import val
from .electrical import ElectricalModel
from .thermal import ThermalModel
from .thermal_controller import BaseThermalController, ThermalControlAction


class PredictiveThermalController(BaseThermalController):
    """
    Receding-horizon constrained thermal-optical optimizer (Strategy 4 & core of Strategy 5).
    """

    def __init__(
        self,
        params: Dict[str, Any],
        horizon_s: float = None,
        force_optimizer_failure: bool = False,
        w_optical: float = 40.0,
        w_fan_energy: float = 1.2,
    ):
        super().__init__(params)
        p2b = params["phase2b"]
        self.horizon_s = float(val(p2b, "prediction_horizon_s") if horizon_s is None else horizon_s)
        self.force_optimizer_failure = bool(force_optimizer_failure)
        self.w_optical = float(w_optical)
        self.w_fan_energy = float(w_fan_energy)

        # Controller's internal nominal models (deliberately decoupled from perturbed plants)
        self.ctrl_elec = ElectricalModel(params)
        self.ctrl_therm = ThermalModel(params)
        self.p_fan_max_batt_w, _, _ = self.ctrl_therm.fan_electrical_power_w(1.0)
        self.i_hw_ceil = self.ctrl_elec.i_out_bulk

        # Pre-cache scalar constants for fast horizon rollout inside SLSQP
        self._g_j = {
            "mode1": 1.0 / (self.ctrl_therm.effective_r_js("mode1") + self.ctrl_therm.r_tim),
            "mode2_blue": 1.0 / (self.ctrl_therm.effective_r_js("mode2_blue") + self.ctrl_therm.r_tim),
        }
        self._c_j = self.ctrl_therm.c_j
        self._c_hs = self.ctrl_therm.c_hs
        self._c_air = self.ctrl_therm.c_air
        self._g_hs_pass = 1.0 / self.ctrl_therm.r_hs_amb_passive
        self._g_hs_act = 1.0 / self.ctrl_therm.r_hs_amb_active
        self._g_aa_pass = 1.0 / self.ctrl_therm.r_air_amb_passive
        self._g_aa_act = 1.0 / self.ctrl_therm.r_air_amb_active
        self._g_he_pass = 1.0 / self.ctrl_therm.r_hs_encl_passive
        self._g_he_act = 1.0 / self.ctrl_therm.r_hs_encl_active
        self._conv_exp = val(p2b, "cooling_convection_exponent")
        self._last_i = self.i_hw_ceil
        self._last_u = self.u_fan_min_active
        self._last_solve_state = None
        self._hold_ticks = 0
        self._over_streak = 0

    def _rollout_horizon(
        self,
        t_j_0: float,
        t_hs_0: float,
        t_air_0: float,
        t_amb_obs: float,
        i_cmd_a: float,
        u_fan: float,
        v_batt_v: float,
        mode: str,
        dt_ctrl_s: float = 1.0,
    ) -> Tuple[float, float, float, float, float, float]:
        """
        Roll out nominal 3-node thermal states forward over [0, horizon_s] using scalar RK2.
        Returns (tj_next, ths_next, tair_next, ths_h_max, tj_h_max, tair_h_max).
        """
        p_fan_batt, _, p_fan_loss = self.ctrl_therm.fan_electrical_power_w(u_fan)
        op0 = self.ctrl_elec.evaluate_mode_at_operating_point(
            mode, i_cmd_a, v_batt_v, t_j_c=t_j_0,
            fan_power_batt_w=p_fan_batt, fan_power_loss_w=p_fan_loss,
        )
        p_led = op0["p_th_leds_w"]
        p_enc = op0["p_encl_w"]

        g_j = self._g_j[mode]
        blend = (max(0.0, min(1.0, u_fan))) ** self._conv_exp
        g_hs = self._g_hs_pass + (self._g_hs_act - self._g_hs_pass) * blend
        g_aa = self._g_aa_pass + (self._g_aa_act - self._g_aa_pass) * blend
        g_he = self._g_he_pass + (self._g_he_act - self._g_he_pass) * blend
        cj, chs, cair = self._c_j, self._c_hs, self._c_air

        def step_rk2(tj: float, ths: float, tair: float, dt: float) -> Tuple[float, float, float]:
            dt1 = (p_led - g_j * (tj - ths)) / cj
            dh1 = (g_j * (tj - ths) - g_hs * (ths - t_amb_obs) - g_he * (ths - tair)) / chs
            da1 = (p_enc + g_he * (ths - tair) - g_aa * (tair - t_amb_obs)) / cair
            tj_m = tj + 0.5 * dt * dt1
            ths_m = ths + 0.5 * dt * dh1
            tair_m = tair + 0.5 * dt * da1
            dt2 = (p_led - g_j * (tj_m - ths_m)) / cj
            dh2 = (g_j * (tj_m - ths_m) - g_hs * (ths_m - t_amb_obs) - g_he * (ths_m - tair_m)) / chs
            da2 = (p_enc + g_he * (ths_m - tair_m) - g_aa * (tair_m - t_amb_obs)) / cair
            return tj + dt * dt2, ths + dt * dh2, tair + dt * da2

        # 1-step-ahead prediction with 0.25 s substeps
        tj, ths, tair = t_j_0, t_hs_0, t_air_0
        sub1 = dt_ctrl_s * 0.25
        for _ in range(4):
            tj, ths, tair = step_rk2(tj, ths, tair, sub1)
        tj_next, ths_next, tair_next = tj, ths, tair

        max_ths = ths_next if ths_next > t_hs_0 else t_hs_0
        max_tj = tj_next if tj_next > t_j_0 else t_j_0
        max_tair = tair_next if tair_next > t_air_0 else t_air_0

        rem_s = self.horizon_s - dt_ctrl_s
        if rem_s > 0.1:
            n_c = max(1, int(round(rem_s / 2.0)))
            dt_c = rem_s / n_c
            for _ in range(n_c):
                tj, ths, tair = step_rk2(tj, ths, tair, dt_c)
                if ths > max_ths:
                    max_ths = ths
                if tj > max_tj:
                    max_tj = tj
                if tair > max_tair:
                    max_tair = tair

        return tj_next, ths_next, tair_next, max_ths, max_tj, max_tair

    def _cost(
        self,
        i_cmd_a: float,
        u_fan: float,
        i_des_a: float,
        t_j_0: float,
        t_hs_0: float,
        t_air_0: float,
        t_amb_obs: float,
        v_batt_v: float,
        mode: str,
        dt_s: float,
    ) -> Tuple[float, Tuple[float, float, float, float, float, float]]:
        """Compute receding-horizon scalar objective."""
        roll = self._rollout_horizon(
            t_j_0, t_hs_0, t_air_0, t_amb_obs, i_cmd_a, u_fan, v_batt_v, mode, dt_s
        )
        _, _, _, max_ths, max_tj, max_tair = roll

        opt_err = ((i_cmd_a - i_des_a) / max(self.i_hw_ceil, 0.05)) ** 2
        p_fan_batt, _, _ = self.ctrl_therm.fan_electrical_power_w(u_fan)
        fan_term = p_fan_batt / max(self.p_fan_max_batt_w, 0.1)

        # Tier 1: Soft cooling onset 2.8 C below limit (38.2 C) triggers proactive fan ramp
        # Tier 2: Hard safety barrier 0.6 C below limit (40.4 C) drives current dimming
        ex_cool = max(0.0, max_ths - (self.t_hs_limit_c - 2.8))
        ex_hs = max(0.0, max_ths - (self.t_hs_limit_c - 0.6))
        ex_j = max(0.0, max_tj - (self.t_j_limit_c - 2.0))
        ex_air = max(0.0, max_tair - (self.t_air_limit_c - 1.5))

        therm_pen = (
            18.0 * (ex_cool ** 2)
            + 600.0 * (ex_hs ** 2)
            + 80.0 * (ex_j ** 2)
            + 80.0 * (ex_air ** 2)
        )
        total = self.w_optical * opt_err + self.w_fan_energy * fan_term + therm_pen
        return float(total), roll

    def _fallback_grid_control(
        self,
        t_j_obs: float,
        t_hs_obs: float,
        t_air_obs: float,
        t_amb_obs: float,
        i_des_a: float,
        i_min_a: float,
        i_max_a: float,
        v_batt_v: float,
        mode: str,
        dt_s: float,
    ) -> Tuple[float, float, Tuple[float, float, float, float, float, float]]:
        """Deterministic safety-shield fallback search if SciPy SLSQP fails."""
        i_hi = float(i_max_a)
        i_lo = float(min(i_min_a, i_hi))
        i_target = float(np.clip(i_des_a, i_lo, i_hi))

        u_cands = [0.0, self.u_fan_min_active, 0.50, 0.75, 1.0]
        i_cands = sorted(set([
            i_lo,
            0.5 * (i_lo + i_target),
            0.8 * i_target if 0.8 * i_target >= i_lo else i_lo,
            i_target,
        ]))

        best_cost = float("inf")
        best_pair = (i_lo, 1.0)
        best_roll = None

        for u_try in u_cands:
            for i_try in i_cands:
                c, r = self._cost(
                    i_try, u_try, i_target, t_j_obs, t_hs_obs, t_air_obs,
                    t_amb_obs, v_batt_v, mode, dt_s
                )
                if c < best_cost:
                    best_cost = c
                    best_pair = (i_try, u_try)
                    best_roll = r

        return best_pair[0], best_pair[1], best_roll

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

        # 2-tick persistence debounce protects against single-sample thermistor noise spikes
        over_now = (
            (t_hs_obs_c >= self.t_hs_limit_c)
            or (t_j_obs_c >= self.t_j_limit_c)
            or (t_air_obs_c >= self.t_air_limit_c)
        )
        if over_now:
            self._over_streak += 1
        else:
            self._over_streak = 0

        if (self._over_streak >= 2) or (t_hs_obs_c >= self.t_hs_limit_c + 1.5):
            return ThermalControlAction(
                i_led_a=0.0,
                fan_speed_frac=0.0,
                should_terminate=True,
                termination_reason="INFEASIBLE_THERMAL_LIMIT",
                pred_t_j_next_c=t_j_obs_c,
                pred_t_hs_next_c=t_hs_obs_c,
                pred_t_air_next_c=t_air_obs_c,
                pred_t_hs_horizon_max_c=t_hs_obs_c,
                solver_status="PREDICTIVE_CUTOFF",
                used_fallback=False,
                solve_time_ms=(time.perf_counter() - t0) * 1000.0,
            )

        i_hi = float(i_max_a)
        i_lo = float(min(i_min_a, i_hi))
        i_target = float(np.clip(i_des_a, i_lo, i_hi))

        used_fallback = False
        solver_status = "SLSQP_OK"

        # Fast-path analytical check first if completely cool or test optimization
        if self.force_optimizer_failure:
            used_fallback = True
            solver_status = "OPTIMIZER_FORCED_FAILURE_FALLBACK"
            i_opt, u_opt, best_roll = self._fallback_grid_control(
                t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                i_target, i_lo, i_hi, v_batt_v, mode, dt_s
            )
        else:
            # Exact global-minimum KKT check: if (i_target, u=0) incurs zero thermal barrier,
            # J(i_target, 0.0) == 0.0 is strictly globally optimal over nonnegative weights.
            c_zero, r_zero = self._cost(
                i_target, 0.0, i_target, t_j_obs_c, t_hs_obs_c, t_air_obs_c,
                t_amb_obs_c, v_batt_v, mode, dt_s
            )
            if c_zero <= 1e-12:
                i_opt, u_opt, best_roll = i_target, 0.0, r_zero
                solver_status = "SLSQP_EXACT_KKT_ZERO"
                self._hold_ticks = 0
                self._last_solve_state = None
            elif (
                self._last_solve_state is not None
                and (
                    (self._hold_ticks < 4 and t_hs_obs_c < (self.t_hs_limit_c - 0.8) and abs(t_hs_obs_c - self._last_solve_state[0]) < 1.2)
                    or (self._hold_ticks < 2 and abs(t_hs_obs_c - self._last_solve_state[0]) < 0.8)
                )
                and abs(i_target - self._last_solve_state[1]) < 0.005
            ):
                # Re-use last SLSQP solution over 5 s ZOH cadence while strictly updating 1-step rollout
                self._hold_ticks += 1
                i_opt = float(np.clip(self._last_i, i_lo, i_hi))
                u_opt = float(self._last_u)
                best_roll = self._rollout_horizon(
                    t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                    i_opt, u_opt, v_batt_v, mode, dt_s
                )
                solver_status = "SLSQP_ZOH_HOLD"
            else:
                self._hold_ticks = 0
                try:
                    # 1) Fast check passive branch only if heatsink still below hot-cutoff margin
                    c_off = float("inf")
                    res_off = None
                    if t_hs_obs_c < (self.t_hs_limit_c - 1.2):
                        res_off = minimize(
                            lambda x: self._cost(
                                float(x[0]), 0.0, i_target,
                                t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                                v_batt_v, mode, dt_s
                            )[0],
                            x0=np.array([i_target]),
                            method="SLSQP",
                            bounds=[(i_lo, i_hi)],
                            options={"ftol": 1e-3, "maxiter": 12},
                        )
                        if res_off.success and np.isfinite(res_off.fun):
                            c_off = float(res_off.fun)

                    # 2) Active fan region u in [u_min_active, 1.0] via warm-started 2D SLSQP
                    i_w0 = float(np.clip(self._last_i, i_lo, i_hi))
                    u_w0 = float(np.clip(self._last_u, self.u_fan_min_active, 1.0))
                    res_on = minimize(
                        lambda x: self._cost(
                            float(x[0]), float(x[1]), i_target,
                            t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                            v_batt_v, mode, dt_s
                        )[0],
                        x0=np.array([i_w0, u_w0]),
                        method="SLSQP",
                        bounds=[(i_lo, i_hi), (self.u_fan_min_active, 1.0)],
                        options={"ftol": 1e-3, "maxiter": 14},
                    )

                    if not ((res_off is not None and res_off.success) or res_on.success):
                        raise RuntimeError("Both SLSQP subproblems failed to converge")

                    c_on = float(res_on.fun) if (res_on.success and np.isfinite(res_on.fun)) else float("inf")

                    if c_off <= c_on:
                        i_opt = float(np.clip(res_off.x[0], i_lo, i_hi))
                        u_opt = 0.0
                    else:
                        i_opt = float(np.clip(res_on.x[0], i_lo, i_hi))
                        u_opt = float(np.clip(res_on.x[1], self.u_fan_min_active, 1.0))

                    self._last_i = i_opt
                    self._last_u = u_opt
                    self._last_solve_state = (t_hs_obs_c, i_target)

                    if not (np.isfinite(i_opt) and np.isfinite(u_opt)):
                        raise RuntimeError("Non-finite solver variables")

                    _, best_roll = self._cost(
                        i_opt, u_opt, i_target, t_j_obs_c, t_hs_obs_c, t_air_obs_c,
                        t_amb_obs_c, v_batt_v, mode, dt_s
                    )
                except Exception as exc:
                    used_fallback = True
                    solver_status = f"SLSQP_FALLBACK:{type(exc).__name__}"
                    i_opt, u_opt, best_roll = self._fallback_grid_control(
                        t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                        i_target, i_lo, i_hi, v_batt_v, mode, dt_s
                    )

        # Infeasibility pre-check: even at min dimmed current & full cooling, does immediate step breach?
        tj_next, ths_next, tair_next, max_ths, max_tj, max_tair = best_roll
        if max_ths > (self.t_hs_limit_c + 0.15) and (i_opt <= i_lo * 1.05) and (u_opt >= 0.98 or u_opt == 0.0):
            # Verify whether worst-case full-fan min-current still heats past limit immediately
            _, ths_min_next, _, min_max_ths, _, _ = self._rollout_horizon(
                t_j_obs_c, t_hs_obs_c, t_air_obs_c, t_amb_obs_c,
                i_lo, 1.0, v_batt_v, mode, dt_s
            )
            if (ths_min_next >= self.t_hs_limit_c) and (ths_min_next > t_hs_obs_c):
                return ThermalControlAction(
                    i_led_a=0.0,
                    fan_speed_frac=0.0,
                    should_terminate=True,
                    termination_reason="INFEASIBLE_THERMAL_LIMIT",
                    pred_t_j_next_c=tj_next,
                    pred_t_hs_next_c=ths_next,
                    pred_t_air_next_c=tair_next,
                    pred_t_hs_horizon_max_c=min_max_ths,
                    solver_status=f"{solver_status}_PRE_ABORT",
                    used_fallback=used_fallback,
                    solve_time_ms=(time.perf_counter() - t0) * 1000.0,
                )

        return ThermalControlAction(
            i_led_a=i_opt,
            fan_speed_frac=u_opt,
            should_terminate=False,
            termination_reason="OK",
            pred_t_j_next_c=tj_next,
            pred_t_hs_next_c=ths_next,
            pred_t_air_next_c=tair_next,
            pred_t_hs_horizon_max_c=max_ths,
            solver_status=solver_status,
            used_fallback=used_fallback,
            solve_time_ms=(time.perf_counter() - t0) * 1000.0,
        )
