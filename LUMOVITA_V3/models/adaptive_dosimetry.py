"""Adaptive Optical Dosimetry Controller and Coupled Physics Simulator (LUMOVITA V3.0 Phase 2A).

Implements:
- Distance-dependent finite-array Lambertian irradiance coupling with wavelength-specific
  Radiant Flux Phi_e(I, T_j) from ElectricalModel and OpticalModel.
- Coupled 3-node thermal ODE integration (LED Junction T_j, MCPCB/Heatsink T_hs, Enclosure T_air)
  using RK4 sub-stepping for stiff junction thermal time constant stability.
- Battery SoC and terminal voltage dynamics (including TPS61165 conservative I_LIM = 0.96 A
  current ceiling below V_batt = 3.28 V for Mode 1 / 3.18 V for Mode 2).
- Open-loop FixedBaselineController vs closed-loop AdaptiveDosimetryController with
  simulated distance feedback, TPS61165 CTRL dimming adaptation, dynamic trapezoidal
  fluence integration, independent Red/NIR/Blue accounting, and infeasible target detection.

All target fluences are treated strictly as research incident surface fluence targets
(never clinical treatment prescriptions).
"""

import time
from typing import Dict, Any, Callable, Optional, Tuple
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from .config_loader import val
from .battery import BatteryPackModel
from .electrical import ElectricalModel
from .optical import OpticalModel
from .thermal import ThermalModel


def generate_distance_profile(
    profile_name: str,
    n_steps: int,
    dt_s: float = 1.0,
    z_nom_mm: float = 50.0,
    seed: int = 20261215,
    z_min_mm: float = 20.0,
    z_max_mm: float = 150.0,
) -> np.ndarray:
    """Generate reproducible working-distance trajectories z(t) in mm."""
    t = np.arange(n_steps, dtype=float) * dt_s
    rng = np.random.default_rng(seed)

    if profile_name == "constant":
        z = np.full(n_steps, z_nom_mm, dtype=float)
    elif profile_name == "constant_30":
        z = np.full(n_steps, 30.0, dtype=float)
    elif profile_name == "constant_80":
        z = np.full(n_steps, 80.0, dtype=float)
    elif profile_name == "constant_150":
        z = np.full(n_steps, 150.0, dtype=float)
    elif profile_name == "step_increase":
        # Starts at 50 mm, steps away to 80 mm at t = 180 s
        z = np.where(t < 180.0, 50.0, 80.0)
    elif profile_name == "step_decrease":
        # Starts at 50 mm, steps closer to 30 mm at t = 180 s
        z = np.where(t < 180.0, 50.0, 30.0)
    elif profile_name == "gradual":
        # Smooth drift away from 40 mm to 85 mm over first 900 s, then holds 85 mm
        z = 40.0 + 45.0 * np.clip(t / 900.0, 0.0, 1.0)
    elif profile_name == "random":
        # Smoothly filtered + instantaneous perturbation around 50 mm (sigma = 8 mm)
        noise = rng.normal(loc=0.0, scale=8.0, size=n_steps)
        z = z_nom_mm + noise
    else:
        raise ValueError(f"Unknown distance profile: {profile_name}")

    return np.clip(z, z_min_mm, z_max_mm)


class AdaptiveDosimetrySimulator:
    """
    Coupled opto-electro-thermal-battery simulator for comparing Fixed Baseline vs
    Adaptive Optical Dosimetry controllers under identical physical operating conditions.
    """

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.p2a = params["phase2a"]

        self.battery = BatteryPackModel(params)
        self.elec = ElectricalModel(params)
        self.opt = OpticalModel(params)
        self.therm = ThermalModel(params)

        self.z_min_mm = val(self.p2a, "working_distance_bounds_mm_min") if "working_distance_bounds_mm_min" in self.p2a else float(self.p2a["working_distance_bounds_mm"]["value"][0])
        self.z_max_mm = val(self.p2a, "working_distance_bounds_mm_max") if "working_distance_bounds_mm_max" in self.p2a else float(self.p2a["working_distance_bounds_mm"]["value"][1])
        self.dt_s = val(self.p2a, "control_dt_s")
        self.max_duration_s = val(self.p2a, "max_exposure_duration_s")
        self.default_target_j_cm2 = val(self.p2a, "target_fluence_research_j_cm2")
        self.ctrl_min_frac = val(self.p2a, "ctrl_min_dim_fraction")
        self.t_hs_limit_c = val(params["thermal_network"], "surface_temp_research_limit_c")

        # Cache finite-array unit-flux spatial maps per (mode, layout_tag, round(z_mm, 3))
        self._geom_cache: Dict[Tuple[str, str, float], Dict[str, Any]] = {}

    def _get_unit_geometry(
        self,
        mode: str,
        positions: Dict[str, np.ndarray],
        layout_tag: str,
        z_mm: float,
        grid_n: int = 81,
    ) -> Dict[str, Any]:
        """
        Evaluate exact finite-array Lambertian spatial transfer factors [mW/cm^2 per 1.0 W]
        on the target mask without approximating away finite array geometry.
        """
        z_key = round(float(z_mm), 3)
        cache_key = (mode, layout_tag, z_key)
        if cache_key in self._geom_cache:
            return self._geom_cache[cache_key]

        ang_r = val(self.params["leds"]["red_660"], "viewing_angle_deg")
        ang_n = val(self.params["leds"]["nir_850"], "viewing_angle_deg")
        ang_b = val(self.params["leds"]["blue_450"], "viewing_angle_deg")

        half = self.opt.mask_size_mm / 2.0

        if mode == "mode1":
            TX, TY, unit_r = self.opt.irradiance_map(
                positions["red_18"], 1.0, ang_r, z_key, grid_n=grid_n
            )
            _, _, unit_n = self.opt.irradiance_map(
                positions["nir_18"], 1.0, ang_n, z_key, grid_n=grid_n
            )
            mask = (np.abs(TX) <= half) & (np.abs(TY) <= half)
            res = {
                "mask": mask,
                "unit_r_mask": unit_r[mask],
                "unit_n_mask": unit_n[mask],
                "unit_b_mask": np.zeros_like(unit_r[mask]),
                "mean_unit_r": float(np.mean(unit_r[mask])),
                "mean_unit_n": float(np.mean(unit_n[mask])),
                "mean_unit_b": 0.0,
            }
        elif mode == "mode2_blue":
            TX, TY, unit_b = self.opt.irradiance_map(
                positions["all_36"], 1.0, ang_b, z_key, grid_n=grid_n
            )
            mask = (np.abs(TX) <= half) & (np.abs(TY) <= half)
            res = {
                "mask": mask,
                "unit_r_mask": np.zeros_like(unit_b[mask]),
                "unit_n_mask": np.zeros_like(unit_b[mask]),
                "unit_b_mask": unit_b[mask],
                "mean_unit_r": 0.0,
                "mean_unit_n": 0.0,
                "mean_unit_b": float(np.mean(unit_b[mask])),
            }
        else:
            raise ValueError(f"Unsupported mode: {mode}")

        self._geom_cache[cache_key] = res
        return res

    def _instantaneous_irradiance(
        self,
        mode: str,
        geom: Dict[str, Any],
        elec_op: Dict[str, Any],
        flux_scale_r: float = 1.0,
        flux_scale_n: float = 1.0,
        flux_scale_b: float = 1.0,
    ) -> Tuple[float, float, float, float, np.ndarray]:
        """Compute instantaneous mean channel irradiances [mW/cm^2] and spatial total map [mW/cm^2]."""
        if mode == "mode1":
            phi_r = elec_op["phi_red_1_w"] * flux_scale_r
            phi_n = elec_op["phi_nir_1_w"] * flux_scale_n
            e_map = phi_r * geom["unit_r_mask"] + phi_n * geom["unit_n_mask"]
            e_r_mean = phi_r * geom["mean_unit_r"]
            e_n_mean = phi_n * geom["mean_unit_n"]
            e_b_mean = 0.0
            e_tot_mean = e_r_mean + e_n_mean
        else:
            phi_b = elec_op["phi_blue_1_w"] * flux_scale_b
            e_map = phi_b * geom["unit_b_mask"]
            e_r_mean = 0.0
            e_n_mean = 0.0
            e_b_mean = phi_b * geom["mean_unit_b"]
            e_tot_mean = e_b_mean
        return e_tot_mean, e_r_mean, e_n_mean, e_b_mean, e_map

    def _rk4_thermal_step(
        self,
        t_j: float,
        t_hs: float,
        t_air: float,
        p_th_led: float,
        p_encl: float,
        t_amb: float,
        dt_s: float,
        mode: str,
        active_cooling: bool = True,
        n_substeps: int = 10,
    ) -> Tuple[float, float, float]:
        """Integrate the 3-node thermal ODE over dt_s using sub-stepped RK4 for stability."""
        r_j_hs = self.therm.effective_r_js(mode) + self.therm.r_tim
        r_hs_amb = self.therm.r_hs_amb_active if active_cooling else self.therm.r_hs_amb_passive
        r_air_amb = self.therm.r_air_amb_active if active_cooling else self.therm.r_air_amb_passive
        r_hs_encl = self.therm.r_hs_encl_active if active_cooling else self.therm.r_hs_encl_passive

        c_j = self.therm.c_j
        c_hs = self.therm.c_hs
        c_air = self.therm.c_air

        def deriv(y: np.ndarray) -> np.ndarray:
            tj, ths, tair = y[0], y[1], y[2]
            dtj = (p_th_led - (tj - ths) / r_j_hs) / c_j
            dths = ((tj - ths) / r_j_hs - (ths - t_amb) / r_hs_amb - (ths - tair) / r_hs_encl) / c_hs
            dtair = (p_encl + (ths - tair) / r_hs_encl - (tair - t_amb) / r_air_amb) / c_air
            return np.array([dtj, dths, dtair], dtype=float)

        y = np.array([t_j, t_hs, t_air], dtype=float)
        h = dt_s / float(n_substeps)
        for _ in range(n_substeps):
            k1 = deriv(y)
            k2 = deriv(y + 0.5 * h * k1)
            k3 = deriv(y + 0.5 * h * k2)
            k4 = deriv(y + h * k3)
            y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

        return float(y[0]), float(y[1]), float(y[2])

    def _compute_reference_irradiance(
        self,
        mode: str,
        positions: Dict[str, np.ndarray],
        layout_tag: str,
        z_ref_mm: float = 50.0,
        grid_n: int = 81,
    ) -> float:
        """Compute baseline nominal irradiance [mW/cm^2] at z_ref_mm, 350.88 mA, T_j=25 C."""
        geom_ref = self._get_unit_geometry(mode, positions, layout_tag, z_ref_mm, grid_n=grid_n)
        op_ref = self.elec.evaluate_mode_at_operating_point(
            mode, self.elec.i_out_bulk, self.battery.v_nom, t_j_c=25.0
        )
        e_ref, _, _, _, _ = self._instantaneous_irradiance(mode, geom_ref, op_ref)
        return e_ref

    def _select_adaptive_current(
        self,
        mode: str,
        z_meas_mm: float,
        positions: Dict[str, np.ndarray],
        layout_tag: str,
        v_batt_v: float,
        t_j_c: float,
        t_hs_c: float,
        e_ref_mw_cm2: float,
        grid_n: int = 81,
    ) -> float:
        """
        Determine hardware-feasible TPS61165 CTRL current command [A]:
        1. Respect hardware ceiling I_hw_ceil = 0.350877 A (0.200 V / 0.57 Ohm).
        2. Enforce TPS61165 conservative I_peak <= 0.96 A (derates below ~3.28 V).
        3. Soft thermal throttle starting at (T_hs_limit - 1.5 C).
        4. Distance adaptation: dim down if z < z_nom so E <= E_ref; maximize safe current if z >= z_nom.
        """
        v_rail = (
            val(self.params["drivers"], "mode1_boost_v_out_v")
            if mode == "mode1"
            else val(self.params["drivers"], "mode2_blue_boost_v_out_v")
        )
        i_hw_ceil = self.elec.i_out_bulk
        i_min_dim = i_hw_ceil * self.ctrl_min_frac

        # TPS61165 guaranteed minimum switch current limit constraint (with 0.8% ESR sag headroom)
        i_ilim_cap = 0.992 * self.elec.max_tps61165_current_a(v_batt_v, v_rail, use_min_ilim=True)
        i_upper = min(i_hw_ceil, i_ilim_cap)

        # Thermal soft-throttle band [T_limit - 1.5 C .. T_limit]
        t_soft_start = self.t_hs_limit_c - 1.5
        if t_hs_c > t_soft_start:
            frac_rem = max(0.0, (self.t_hs_limit_c - t_hs_c) / 1.5)
            i_therm_cap = i_min_dim + frac_rem * (i_upper - i_min_dim)
            i_upper = min(i_upper, i_therm_cap)

        i_upper = max(i_upper, i_min_dim * 0.5)
        if i_upper <= i_min_dim:
            return float(i_upper)

        # Evaluate E at i_upper for current measured distance
        geom = self._get_unit_geometry(mode, positions, layout_tag, z_meas_mm, grid_n=grid_n)

        def eval_e(i_try: float) -> float:
            op = self.elec.evaluate_mode_at_operating_point(mode, i_try, v_batt_v, t_j_c=t_j_c)
            e_tot, _, _, _, _ = self._instantaneous_irradiance(mode, geom, op)
            return e_tot

        e_at_upper = eval_e(i_upper)
        if e_at_upper <= e_ref_mw_cm2:
            return float(i_upper)

        e_at_min = eval_e(i_min_dim)
        if e_at_min >= e_ref_mw_cm2:
            return float(i_min_dim)

        # Solve monotonically for I_cmd in [i_min_dim, i_upper] matching E == e_ref_mw_cm2
        try:
            i_sol = brentq(lambda x: eval_e(x) - e_ref_mw_cm2, i_min_dim, i_upper, xtol=1e-4)
            return float(np.clip(i_sol, i_min_dim, i_upper))
        except ValueError:
            return float(i_upper)

    def run_episode(
        self,
        controller_type: str,
        mode: str = "mode1",
        layout: str = "checkerboard",
        positions: Optional[Dict[str, np.ndarray]] = None,
        layout_tag: Optional[str] = None,
        z_profile: Optional[np.ndarray] = None,
        profile_name: str = "constant",
        target_fluence_j_cm2: Optional[float] = None,
        initial_soc: float = 0.85,
        soc_floor: Optional[float] = None,
        t_amb_c: float = 25.0,
        active_cooling: bool = True,
        flux_scale_r: float = 1.0,
        flux_scale_n: float = 1.0,
        flux_scale_b: float = 1.0,
        use_thermal_droop: bool = True,
        z_meas_noise_std_mm: float = 0.0,
        seed: int = 20261215,
        grid_n: int = 81,
    ) -> Dict[str, Any]:
        """
        Execute one closed-loop or fixed-baseline simulated exposure episode.
        Returns full metrics dict plus step-by-step time-series DataFrame.
        """
        t_wall_start = time.perf_counter()

        if controller_type not in ("fixed", "adaptive"):
            raise ValueError(f"controller_type must be 'fixed' or 'adaptive', got {controller_type}")

        target_h = float(self.default_target_j_cm2 if target_fluence_j_cm2 is None else target_fluence_j_cm2)
        if target_h <= 0.0:
            raise ValueError("target_fluence_j_cm2 must be strictly positive")

        if positions is None:
            positions = self.opt.generate_led_positions(layout)
            tag = layout if layout_tag is None else layout_tag
        else:
            tag = "custom" if layout_tag is None else layout_tag

        dt_s = self.dt_s
        max_steps = int(round(self.max_duration_s / dt_s))

        if z_profile is None:
            z_profile = generate_distance_profile(
                profile_name, max_steps + 1, dt_s=dt_s, seed=seed,
                z_min_mm=self.z_min_mm, z_max_mm=self.z_max_mm
            )
        elif len(z_profile) < max_steps + 1:
            # Pad with final distance if shorter
            pad_len = (max_steps + 1) - len(z_profile)
            z_profile = np.concatenate([z_profile, np.full(pad_len, z_profile[-1])])

        rng = np.random.default_rng(seed + 99)

        # Reference nominal irradiance at 50 mm, 25 C, nominal current (fixed timer design basis)
        e_ref_nom = self._compute_reference_irradiance(mode, positions, tag, z_ref_mm=50.0, grid_n=grid_n)
        t_fixed_duration_s = (target_h * 1000.0) / e_ref_nom

        # Initial physical states
        soc = float(initial_soc)
        active_soc_floor = self.battery.soc_min_usable if soc_floor is None else float(soc_floor)
        t_j = float(t_amb_c)
        t_hs = float(t_amb_c)
        t_air = float(t_amb_c)

        h_tot_j_cm2 = 0.0
        h_ctrl_est_j_cm2 = 0.0
        h_red_j_cm2 = 0.0
        h_nir_j_cm2 = 0.0
        h_blue_j_cm2 = 0.0
        energy_batt_wh = 0.0

        h_map_accum = None
        e_prev = None
        er_prev = None
        en_prev = None
        eb_prev = None
        map_prev = None

        ilim_violations = 0
        thermal_violations = 0
        soc_violations = 0

        termination_reason = "INFEASIBLE_TIMEOUT"
        feasible = False

        rows = []

        for step in range(max_steps + 1):
            t_s = step * dt_s
            z_true = float(np.clip(z_profile[step], self.z_min_mm, self.z_max_mm))

            # Estimate battery voltage under approximate load current first
            i_approx_batt = (2.5 / max(self.battery.v_oc_from_soc(soc), 3.0))
            v_batt = self.battery.terminal_voltage(soc, i_discharge_a=i_approx_batt)

            # Controller stopping criteria BEFORE applying next step
            if controller_type == "fixed":
                if t_s >= t_fixed_duration_s:
                    termination_reason = "FIXED_TIMER_EXPIRED"
                    feasible = True
                    break
            else:
                if h_ctrl_est_j_cm2 >= target_h:
                    termination_reason = "TARGET_FLUENCE_REACHED"
                    feasible = True
                    break

            # Hard physical / safety termination checks
            if t_hs >= self.t_hs_limit_c:
                thermal_violations += 1
                termination_reason = "INFEASIBLE_THERMAL_LIMIT"
                feasible = False
                break
            if soc <= active_soc_floor or v_batt < val(self.params["battery"], "v_cutoff_system_v"):
                soc_violations += 1
                termination_reason = "INFEASIBLE_BATTERY_DEPLETED"
                feasible = False
                break
            if step == max_steps:
                termination_reason = "INFEASIBLE_TIMEOUT"
                feasible = False
                break

            # Determine LED total current command & controller-estimated irradiance (no photodiode sensor)
            t_j_for_opt = t_j if use_thermal_droop else 25.0
            if controller_type == "fixed":
                i_cmd = self.elec.i_out_bulk
                z_meas = z_true
            else:
                z_meas = z_true + (float(rng.normal(0.0, z_meas_noise_std_mm)) if z_meas_noise_std_mm > 0.0 else 0.0)
                z_meas = float(np.clip(z_meas, self.z_min_mm, self.z_max_mm))
                i_cmd = self._select_adaptive_current(
                    mode, z_meas, positions, tag, v_batt, t_j_for_opt, t_hs, e_ref_nom, grid_n=grid_n
                )

            # Evaluate true electro-optical point (with loaded V_batt feedback for adaptive I_LIM safety)
            op = self.elec.evaluate_mode_at_operating_point(
                mode, i_cmd, v_batt, t_j_c=t_j_for_opt, include_fan=active_cooling
            )
            v_batt = self.battery.terminal_voltage(soc, i_discharge_a=op["i_batt_a"])
            if controller_type == "adaptive":
                i_cmd = self._select_adaptive_current(
                    mode, z_meas, positions, tag, v_batt, t_j_for_opt, t_hs, e_ref_nom, grid_n=grid_n
                )
            op = self.elec.evaluate_mode_at_operating_point(
                mode, i_cmd, v_batt, t_j_c=t_j_for_opt, include_fan=active_cooling
            )
            v_batt = self.battery.terminal_voltage(soc, i_discharge_a=op["i_batt_a"])

            if not op["within_min_ilim"]:
                ilim_violations += 1

            geom = self._get_unit_geometry(mode, positions, tag, z_true, grid_n=grid_n)
            e_tot, e_r, e_n, e_b, e_map = self._instantaneous_irradiance(
                mode, geom, op,
                flux_scale_r=flux_scale_r, flux_scale_n=flux_scale_n, flux_scale_b=flux_scale_b
            )
            geom_meas = self._get_unit_geometry(mode, positions, tag, z_meas, grid_n=grid_n)
            e_ctrl_est_1, _, _, _, _ = self._instantaneous_irradiance(mode, geom_meas, op)

            if step == 0:
                h_map_accum = np.zeros_like(e_map)
                e_prev, er_prev, en_prev, eb_prev, map_prev = e_tot, e_r, e_n, e_b, e_map

            rows.append({
                "time_s": t_s,
                "z_mm": z_true,
                "i_cmd_ma": i_cmd * 1000.0,
                "v_batt_v": v_batt,
                "soc": soc,
                "i_peak_a": op["i_peak_a"],
                "within_min_ilim": op["within_min_ilim"],
                "p_batt_w": op["p_sys_batt_w"],
                "t_j_c": t_j,
                "t_hs_c": t_hs,
                "t_air_c": t_air,
                "e_tot_mw_cm2": e_tot,
                "e_red_mw_cm2": e_r,
                "e_nir_mw_cm2": e_n,
                "e_blue_mw_cm2": e_b,
                "h_tot_j_cm2": h_tot_j_cm2,
                "h_red_j_cm2": h_red_j_cm2,
                "h_nir_j_cm2": h_nir_j_cm2,
                "h_blue_j_cm2": h_blue_j_cm2,
            })

            # Sub-step time step (handle fractional last step for fixed timer)
            dt_step = dt_s
            if controller_type == "fixed" and (t_s + dt_s > t_fixed_duration_s):
                dt_step = max(1e-6, t_fixed_duration_s - t_s)

            # Advance thermal & battery states over dt_step
            t_j_next, t_hs_next, t_air_next = self._rk4_thermal_step(
                t_j, t_hs, t_air, op["p_th_leds_w"], op["p_encl_w"],
                t_amb_c, dt_step, mode=mode, active_cooling=active_cooling
            )
            # Energy consumed during dt_step [Wh]
            de_wh = op["p_sys_batt_w"] * (dt_step / 3600.0)
            energy_batt_wh += de_wh
            soc_next = max(0.0, soc - de_wh / self.battery.e_nom_wh)

            # End-of-interval irradiance at t + dt_step for trapezoidal fluence integration
            z_next = float(np.clip(z_profile[min(step + 1, len(z_profile) - 1)], self.z_min_mm, self.z_max_mm))
            t_j_next_opt = t_j_next if use_thermal_droop else 25.0
            op_next = self.elec.evaluate_mode_at_operating_point(
                mode, i_cmd, v_batt, t_j_c=t_j_next_opt, include_fan=active_cooling
            )
            geom_next = self._get_unit_geometry(mode, positions, tag, z_next, grid_n=grid_n)
            e_tot_2, e_r_2, e_n_2, e_b_2, e_map_2 = self._instantaneous_irradiance(
                mode, geom_next, op_next,
                flux_scale_r=flux_scale_r, flux_scale_n=flux_scale_n, flux_scale_b=flux_scale_b
            )
            e_ctrl_est_2, _, _, _, _ = self._instantaneous_irradiance(mode, geom_next, op_next)

            h_tot_j_cm2 += 0.5 * (e_tot + e_tot_2) * 1e-3 * dt_step
            h_ctrl_est_j_cm2 += 0.5 * (e_ctrl_est_1 + e_ctrl_est_2) * 1e-3 * dt_step
            h_red_j_cm2 += 0.5 * (e_r + e_r_2) * 1e-3 * dt_step
            h_nir_j_cm2 += 0.5 * (e_n + e_n_2) * 1e-3 * dt_step
            h_blue_j_cm2 += 0.5 * (e_b + e_b_2) * 1e-3 * dt_step
            h_map_accum += 0.5 * (e_map + e_map_2) * 1e-3 * dt_step

            t_j, t_hs, t_air, soc = t_j_next, t_hs_next, t_air_next, soc_next

            if controller_type == "fixed" and (t_s + dt_step >= t_fixed_duration_s - 1e-9):
                # Record terminal state and exit
                rows.append({
                    "time_s": t_s + dt_step,
                    "z_mm": z_next,
                    "i_cmd_ma": i_cmd * 1000.0,
                    "v_batt_v": v_batt,
                    "soc": soc,
                    "i_peak_a": op_next["i_peak_a"],
                    "within_min_ilim": op_next["within_min_ilim"],
                    "p_batt_w": op_next["p_sys_batt_w"],
                    "t_j_c": t_j,
                    "t_hs_c": t_hs,
                    "t_air_c": t_air,
                    "e_tot_mw_cm2": e_tot_2,
                    "e_red_mw_cm2": e_r_2,
                    "e_nir_mw_cm2": e_n_2,
                    "e_blue_mw_cm2": e_b_2,
                    "h_tot_j_cm2": h_tot_j_cm2,
                    "h_red_j_cm2": h_red_j_cm2,
                    "h_nir_j_cm2": h_nir_j_cm2,
                    "h_blue_j_cm2": h_blue_j_cm2,
                })
                termination_reason = "FIXED_TIMER_EXPIRED"
                feasible = True
                break

            if controller_type == "adaptive" and h_ctrl_est_j_cm2 >= target_h:
                rows.append({
                    "time_s": t_s + dt_step,
                    "z_mm": z_next,
                    "i_cmd_ma": i_cmd * 1000.0,
                    "v_batt_v": v_batt,
                    "soc": soc,
                    "i_peak_a": op_next["i_peak_a"],
                    "within_min_ilim": op_next["within_min_ilim"],
                    "p_batt_w": op_next["p_sys_batt_w"],
                    "t_j_c": t_j,
                    "t_hs_c": t_hs,
                    "t_air_c": t_air,
                    "e_tot_mw_cm2": e_tot_2,
                    "e_red_mw_cm2": e_r_2,
                    "e_nir_mw_cm2": e_n_2,
                    "e_blue_mw_cm2": e_b_2,
                    "h_tot_j_cm2": h_tot_j_cm2,
                    "h_red_j_cm2": h_red_j_cm2,
                    "h_nir_j_cm2": h_nir_j_cm2,
                    "h_blue_j_cm2": h_blue_j_cm2,
                })
                termination_reason = "TARGET_FLUENCE_REACHED"
                feasible = True
                break

        df_ts = pd.DataFrame(rows)
        exec_time_ms = (time.perf_counter() - t_wall_start) * 1000.0

        final_time_s = float(df_ts["time_s"].iloc[-1]) if len(df_ts) > 0 else 0.0
        fluence_err_j_cm2 = h_tot_j_cm2 - target_h
        fluence_err_pct = (fluence_err_j_cm2 / target_h) * 100.0

        # Spatial uniformity of delivered cumulative incident fluence on 40x40 mm mask
        if h_map_accum is not None and float(np.mean(h_map_accum)) > 0.0:
            h_mean = float(np.mean(h_map_accum))
            h_std = float(np.std(h_map_accum))
            h_cv_pct = (h_std / h_mean) * 100.0
            h_min_max = float(np.min(h_map_accum) / np.max(h_map_accum))
        else:
            h_cv_pct = float("nan")
            h_min_max = float("nan")

        # Count thermal exceedances across time series as well
        max_t_hs = float(df_ts["t_hs_c"].max()) if len(df_ts) > 0 else t_hs
        if max_t_hs > self.t_hs_limit_c and thermal_violations == 0:
            thermal_violations = int((df_ts["t_hs_c"] > self.t_hs_limit_c).sum())

        return {
            "controller": controller_type,
            "mode": mode,
            "layout": tag,
            "profile_name": profile_name,
            "target_fluence_j_cm2": target_h,
            "achieved_fluence_j_cm2": h_tot_j_cm2,
            "achieved_red_j_cm2": h_red_j_cm2,
            "achieved_nir_j_cm2": h_nir_j_cm2,
            "achieved_blue_j_cm2": h_blue_j_cm2,
            "fluence_error_j_cm2": fluence_err_j_cm2,
            "fluence_error_pct": fluence_err_pct,
            "abs_fluence_error_pct": abs(fluence_err_pct),
            "completion_time_s": final_time_s,
            "completion_time_min": final_time_s / 60.0,
            "energy_consumed_wh": energy_batt_wh,
            "spatial_fluence_cv_pct": h_cv_pct,
            "spatial_fluence_min_max": h_min_max,
            "max_t_j_c": float(df_ts["t_j_c"].max()) if len(df_ts) > 0 else t_j,
            "max_t_hs_c": max_t_hs,
            "min_v_batt_v": float(df_ts["v_batt_v"].min()) if len(df_ts) > 0 else self.battery.terminal_voltage(soc),
            "final_soc": soc,
            "max_i_peak_a": float(df_ts["i_peak_a"].max()) if len(df_ts) > 0 else 0.0,
            "ilim_violations": int(ilim_violations),
            "thermal_violations": int(thermal_violations),
            "soc_violations": int(soc_violations),
            "total_violations": int(ilim_violations + thermal_violations + soc_violations),
            "feasible": bool(feasible),
            "termination_reason": termination_reason,
            "cpu_exec_time_ms": exec_time_ms,
            "timeseries": df_ts,
        }
