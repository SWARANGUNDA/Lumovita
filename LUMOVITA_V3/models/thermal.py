"""Coupled 3-node lumped-parameter thermal network model for LUMOVITA V3.0."""

from typing import Dict, Any, Tuple
import numpy as np
from scipy.integrate import solve_ivp

from .config_loader import val


class ThermalModel:
    """
    3-node thermal ODE network (LED Junction T_j, MCPCB/Heatsink T_hs, Enclosure Air T_air):
      C_j   * dT_j/dt   = P_th_led - (T_j - T_hs) / R_j_hs
      C_hs  * dT_hs/dt  = (T_j - T_hs) / R_j_hs - (T_hs - T_amb) / R_hs_amb - (T_hs - T_air) / R_hs_encl
      C_air * dT_air/dt = P_encl + (T_hs - T_air) / R_hs_encl - (T_air - T_amb) / R_air_amb

    Steady-state energy balance check:
      (T_hs_ss - T_amb)/R_hs_amb + (T_air_ss - T_amb)/R_air_amb == P_th_led + P_encl == P_th_total
    """

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.tn = params["thermal_network"]
        self.leds = params["leds"]

        self.r_tim = val(self.tn, "r_tim_k_per_w")
        self.r_hs_amb_active = val(self.tn, "r_hs_air_active_k_per_w")
        self.r_hs_amb_passive = val(self.tn, "r_hs_air_passive_k_per_w")
        self.r_air_amb_active = val(self.tn, "r_air_amb_active_k_per_w")
        self.r_air_amb_passive = val(self.tn, "r_air_amb_passive_k_per_w")
        # Weak coupling between rear of MCPCB and internal enclosure air
        self.r_hs_encl_active = 4.50
        self.r_hs_encl_passive = 12.00

        self.c_j = val(self.tn, "c_th_j_j_per_k")
        self.c_hs = val(self.tn, "c_th_hs_j_per_k")
        self.c_air = val(self.tn, "c_th_air_j_per_k")

    def effective_r_js(self, mode: str = "mode1") -> float:
        """Compute parallel junction-to-solder thermal resistance across 36 active emitters."""
        if mode == "mode1":
            r_r = val(self.leds["red_660"], "r_th_js_real_k_per_w")
            r_n = val(self.leds["nir_850"], "r_th_js_real_k_per_w")
            g_tot = (18.0 / r_r) + (18.0 / r_n)
            return 1.0 / g_tot
        elif mode == "mode2_blue":
            r_b = val(self.leds["blue_450"], "r_th_js_real_k_per_w")
            return r_b / 36.0
        else:
            raise ValueError(f"Unknown mode: {mode}")

    def steady_state_analytical(
        self,
        p_th_led_w: float,
        p_encl_w: float,
        t_amb_c: float,
        active_cooling: bool = True,
        mode: str = "mode1",
    ) -> Dict[str, float]:
        """Exact closed-form linear matrix solution for steady-state temperatures."""
        r_j_hs = self.effective_r_js(mode) + self.r_tim
        r_hs_amb = self.r_hs_amb_active if active_cooling else self.r_hs_amb_passive
        r_air_amb = self.r_air_amb_active if active_cooling else self.r_air_amb_passive
        r_hs_encl = self.r_hs_encl_active if active_cooling else self.r_hs_encl_passive

        g_j = 1.0 / r_j_hs
        g_hs = 1.0 / r_hs_amb
        g_he = 1.0 / r_hs_encl
        g_aa = 1.0 / r_air_amb

        # Matrix A * [dT_j, dT_hs, dT_air]^T = [p_th_led_w, 0, p_encl_w]^T
        A = np.array([
            [g_j, -g_j, 0.0],
            [-g_j, g_j + g_hs + g_he, -g_he],
            [0.0, -g_he, g_he + g_aa],
        ])
        b = np.array([p_th_led_w, 0.0, p_encl_w])
        dT = np.linalg.solve(A, b)

        t_j_ss = t_amb_c + float(dT[0])
        t_hs_ss = t_amb_c + float(dT[1])
        t_air_ss = t_amb_c + float(dT[2])

        q_out_amb = (t_hs_ss - t_amb_c) / r_hs_amb + (t_air_ss - t_amb_c) / r_air_amb
        residual_w = q_out_amb - (p_th_led_w + p_encl_w)

        return {
            "t_j_ss_c": t_j_ss,
            "t_hs_ss_c": t_hs_ss,
            "t_air_ss_c": t_air_ss,
            "q_total_gen_w": p_th_led_w + p_encl_w,
            "q_out_ambient_w": q_out_amb,
            "energy_balance_residual_w": residual_w,
        }

    def simulate_transient(
        self,
        p_th_led_w: float,
        p_encl_w: float,
        t_amb_c: float,
        duration_s: float = 3600.0,
        active_cooling: bool = True,
        fan_fail_at_s: float = None,
        mode: str = "mode1",
        n_points: int = 361,
    ) -> Dict[str, Any]:
        """Integrate the 3-node thermal ODE system using scipy.integrate.solve_ivp."""
        r_j_hs = self.effective_r_js(mode) + self.r_tim
        g_j = 1.0 / r_j_hs

        def get_conductances(t_sec: float) -> Tuple[float, float, float]:
            is_act = active_cooling and (fan_fail_at_s is None or t_sec < fan_fail_at_s)
            r_hs_amb = self.r_hs_amb_active if is_act else self.r_hs_amb_passive
            r_air_amb = self.r_air_amb_active if is_act else self.r_air_amb_passive
            r_hs_encl = self.r_hs_encl_active if is_act else self.r_hs_encl_passive
            return 1.0 / r_hs_amb, 1.0 / r_air_amb, 1.0 / r_hs_encl

        def rhs(t: float, y: np.ndarray) -> np.ndarray:
            t_j, t_hs, t_air = y
            g_hs, g_aa, g_he = get_conductances(t)
            dt_j = (p_th_led_w - g_j * (t_j - t_hs)) / self.c_j
            dt_hs = (g_j * (t_j - t_hs) - g_hs * (t_hs - t_amb_c) - g_he * (t_hs - t_air)) / self.c_hs
            dt_air = (p_encl_w + g_he * (t_hs - t_air) - g_aa * (t_air - t_amb_c)) / self.c_air
            return np.array([dt_j, dt_hs, dt_air])

        t_eval = np.linspace(0.0, duration_s, n_points)
        y0 = np.array([t_amb_c, t_amb_c, t_amb_c])

        if fan_fail_at_s is not None and 0.0 < fan_fail_at_s < duration_s:
            t_eval_1 = t_eval[t_eval <= fan_fail_at_s]
            if t_eval_1[-1] < fan_fail_at_s:
                t_eval_1 = np.append(t_eval_1, fan_fail_at_s)
            sol1 = solve_ivp(rhs, (0.0, fan_fail_at_s), y0, method="BDF", t_eval=t_eval_1, rtol=1e-7, atol=1e-9)
            y_mid = sol1.y[:, -1]
            t_eval_2 = t_eval[t_eval > fan_fail_at_s]
            sol2 = solve_ivp(rhs, (fan_fail_at_s, duration_s), y_mid, method="BDF", t_eval=t_eval_2, rtol=1e-7, atol=1e-9)
            # Filter out inserted junction point if not in original t_eval
            keep_1 = np.isin(t_eval_1, t_eval)
            t_out = np.concatenate([sol1.t[keep_1], sol2.t])
            y_out = np.hstack([sol1.y[:, keep_1], sol2.y])
        else:
            sol = solve_ivp(rhs, (0.0, duration_s), y0, method="BDF", t_eval=t_eval, rtol=1e-7, atol=1e-9)
            t_out = sol.t
            y_out = sol.y

        return {
            "time_s": t_out,
            "time_min": t_out / 60.0,
            "t_j_c": y_out[0],
            "t_hs_c": y_out[1],
            "t_air_c": y_out[2],
            "t_j_final_c": float(y_out[0, -1]),
            "t_hs_final_c": float(y_out[1, -1]),
            "t_air_final_c": float(y_out[2, -1]),
        }

    def variable_conductances(
        self,
        fan_speed_frac: float = 1.0,
        fan_health: float = 1.0,
        ventilation_factor: float = 1.0,
        r_th_scale: float = 1.0,
    ) -> Tuple[float, float, float]:
        """
        Compute effective heatsink->ambient, air->ambient, and heatsink->enclosure
        thermal conductances [W/K] under hypothetical PWM fan speed u in [0, 1],
        fan effectiveness health factor, enclosure vent blockage factor, and
        resistance uncertainty scale.

        Limiting cases match Phase 1 conductances strictly:
        - u_eff = 0 -> pure passive natural convection
        - u_eff = 1 -> nominal active forced convection
        """
        u_cmd = float(np.clip(fan_speed_frac, 0.0, 1.0))
        u_eff = float(np.clip(u_cmd * fan_health, 0.0, 1.5))
        p2b = self.params.get("phase2b", {})
        conv_exp = val(p2b, "cooling_convection_exponent") if "cooling_convection_exponent" in p2b else 0.7

        g_hs_pass = 1.0 / (self.r_hs_amb_passive * r_th_scale)
        g_hs_act = 1.0 / (self.r_hs_amb_active * r_th_scale)
        g_aa_pass = 1.0 / (self.r_air_amb_passive * r_th_scale)
        g_aa_act = 1.0 / (self.r_air_amb_active * r_th_scale)
        g_he_pass = 1.0 / (self.r_hs_encl_passive * r_th_scale)
        g_he_act = 1.0 / (self.r_hs_encl_active * r_th_scale)

        blend = u_eff ** conv_exp
        g_hs = (g_hs_pass + (g_hs_act - g_hs_pass) * blend) * float(ventilation_factor)
        g_aa = (g_aa_pass + (g_aa_act - g_aa_pass) * blend) * float(ventilation_factor)
        g_he = g_he_pass + (g_he_act - g_he_pass) * blend
        return float(g_hs), float(g_aa), float(g_he)

    def fan_electrical_power_w(
        self,
        fan_speed_frac: float,
        fan_health: float = 1.0,
        fan_stalled_draw: bool = False,
    ) -> Tuple[float, float, float]:
        """
        Hypothetical PWM 5V fan + TPS61023 boost converter power model:
        Returns (p_fan_batt_w, p_fan_shaft_w, p_fan_encl_loss_w).
        """
        u = float(np.clip(fan_speed_frac, 0.0, 1.0))
        if u <= 0.0:
            return 0.0, 0.0, 0.0
        # Open-circuit fan fault draws 0 W unless stalled-rotor draw explicitly enabled
        if fan_health <= 0.0 and not fan_stalled_draw:
            return 0.0, 0.0, 0.0

        p_max_load = val(self.tn, "fan_voltage_v") * val(self.tn, "fan_current_a")
        eta_aux = val(self.params["drivers"]["aux_fan_tps61023"], "efficiency")
        p2b = self.params.get("phase2b", {})
        pwr_exp = val(p2b, "fan_power_exponent") if "fan_power_exponent" in p2b else 2.2

        p_fan_load = p_max_load * (u ** pwr_exp)
        p_fan_batt = p_fan_load / eta_aux
        p_fan_loss = p_fan_batt - p_fan_load
        # Note: electrical conversion loss + enclosed air stirrer dissipation remain modest
        return float(p_fan_batt), float(p_fan_load), float(p_fan_loss)

    def steady_state_variable_cooling(
        self,
        p_th_led_w: float,
        p_encl_w: float,
        t_amb_c: float,
        fan_speed_frac: float = 1.0,
        mode: str = "mode1",
        fan_health: float = 1.0,
        ventilation_factor: float = 1.0,
        r_th_scale: float = 1.0,
    ) -> Dict[str, float]:
        """Exact closed-form matrix steady state under variable fan speed and plant perturbations."""
        r_j_hs = (self.effective_r_js(mode) + self.r_tim) * r_th_scale
        g_j = 1.0 / r_j_hs
        g_hs, g_aa, g_he = self.variable_conductances(
            fan_speed_frac, fan_health, ventilation_factor, r_th_scale
        )
        A = np.array([
            [g_j, -g_j, 0.0],
            [-g_j, g_j + g_hs + g_he, -g_he],
            [0.0, -g_he, g_he + g_aa],
        ])
        b = np.array([p_th_led_w, 0.0, p_encl_w])
        dT = np.linalg.solve(A, b)
        tj = t_amb_c + float(dT[0])
        ths = t_amb_c + float(dT[1])
        tair = t_amb_c + float(dT[2])
        q_out = (ths - t_amb_c) * g_hs + (tair - t_amb_c) * g_aa
        return {
            "t_j_ss_c": tj,
            "t_hs_ss_c": ths,
            "t_air_ss_c": tair,
            "q_total_gen_w": p_th_led_w + p_encl_w,
            "q_out_ambient_w": q_out,
            "energy_balance_residual_w": q_out - (p_th_led_w + p_encl_w),
        }

    def step_rk4_variable(
        self,
        t_j_c: float,
        t_hs_c: float,
        t_air_c: float,
        p_th_led_w: float,
        p_encl_w: float,
        t_amb_c: float,
        dt_s: float,
        fan_speed_frac: float = 1.0,
        mode: str = "mode1",
        fan_health: float = 1.0,
        ventilation_factor: float = 1.0,
        r_th_scale: float = 1.0,
        c_th_scale: float = 1.0,
        n_substeps: int = 10,
    ) -> Dict[str, float]:
        """
        Sub-stepped RK4 integration of the 3-node thermal network over dt_s,
        returning updated node temperatures and exact integrated heat balance [J].
        """
        r_j_hs = (self.effective_r_js(mode) + self.r_tim) * r_th_scale
        g_j = 1.0 / r_j_hs
        g_hs, g_aa, g_he = self.variable_conductances(
            fan_speed_frac, fan_health, ventilation_factor, r_th_scale
        )
        c_j = self.c_j * c_th_scale
        c_hs = self.c_hs * c_th_scale
        c_air = self.c_air * c_th_scale

        def deriv(y: np.ndarray) -> np.ndarray:
            tj, ths, tair = y[0], y[1], y[2]
            dtj = (p_th_led_w - g_j * (tj - ths)) / c_j
            dths = (g_j * (tj - ths) - g_hs * (ths - t_amb_c) - g_he * (ths - tair)) / c_hs
            dtair = (p_encl_w + g_he * (ths - tair) - g_aa * (tair - t_amb_c)) / c_air
            return np.array([dtj, dths, dtair], dtype=float)

        def q_amb_inst(y: np.ndarray) -> float:
            return float(g_hs * (y[1] - t_amb_c) + g_aa * (y[2] - t_amb_c))

        y = np.array([t_j_c, t_hs_c, t_air_c], dtype=float)
        h = float(dt_s) / float(n_substeps)
        q_out_j = 0.0
        for _ in range(n_substeps):
            k1 = deriv(y)
            k2 = deriv(y + 0.5 * h * k1)
            k3 = deriv(y + 0.5 * h * k2)
            k4 = deriv(y + h * k3)
            y_next = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            # Integrate boundary heat loss via trapezoidal rule over substep
            q_out_j += 0.5 * (q_amb_inst(y) + q_amb_inst(y_next)) * h
            y = y_next

        q_gen_j = (p_th_led_w + p_encl_w) * float(dt_s)
        d_stored_j = float(
            c_j * (y[0] - t_j_c) + c_hs * (y[1] - t_hs_c) + c_air * (y[2] - t_air_c)
        )
        return {
            "t_j_c": float(y[0]),
            "t_hs_c": float(y[1]),
            "t_air_c": float(y[2]),
            "q_gen_j": float(q_gen_j),
            "q_out_amb_j": float(q_out_j),
            "d_stored_j": d_stored_j,
            "energy_residual_j": float(q_gen_j - q_out_j - d_stored_j),
        }
