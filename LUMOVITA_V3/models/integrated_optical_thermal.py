"""Integrated Optical-Thermal Plant & Closed-Loop Simulator (LUMOVITA V3.0 Phase 2B).

Deliberately decouples the simulated physical plant (with arbitrary R_th/C_th mismatches,
fan faults, vent restrictions, flux variations, ambient transients, sensor noise, and
measurement latency) from the causal controller models across 5 strategies:
  1. passive
  2. constant_active
  3. reactive
  4. predictive_thermal
  5. integrated_optical_thermal

Supports repeated exposure cycles (e.g., 3x 4 J/cm^2 sessions with cooling breaks),
continuous operation, nominal vs Phase 2A optimized geometry, and exact thermal/electrical
energy-conservation tracking.
"""

from collections import deque
from dataclasses import dataclass
import time
from typing import Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from .config_loader import val
from .battery import BatteryPackModel
from .electrical import ElectricalModel
from .optical import OpticalModel
from .thermal import ThermalModel
from .adaptive_dosimetry import generate_distance_profile
from .thermal_controller import (
    PassiveThermalController,
    ConstantActiveThermalController,
    ReactiveThresholdThermalController,
)
from .predictive_thermal import PredictiveThermalController


@dataclass
class ThermalPlantPerturbations:
    """Independent plant-side physical parameters unseen by the causal controller."""
    r_th_scale: float = 1.0
    c_th_scale: float = 1.0
    fan_health: float = 1.0
    fan_fail_at_s: Optional[float] = None
    fan_stalled_draw: bool = False
    ventilation_factor: float = 1.0
    flux_scale_r: float = 1.0
    flux_scale_n: float = 1.0
    flux_scale_b: float = 1.0
    sensor_noise_temp_std_c: float = 0.0
    sensor_latency_s: int = 0
    z_meas_noise_std_mm: float = 0.0


def generate_ambient_profile(
    profile_name: str,
    n_steps: int,
    dt_s: float = 1.0,
    base_temp_c: float = 25.0,
) -> np.ndarray:
    """Generate ambient temperature trajectory T_amb(t) in degC."""
    t = np.arange(n_steps, dtype=float) * dt_s
    if profile_name == "constant":
        return np.full(n_steps, float(base_temp_c), dtype=float)
    elif profile_name == "sudden_jump":
        # Starts at base_temp_c (e.g. 25 C), jumps +12 C at t = 180 s
        return np.where(t < 180.0, float(base_temp_c), float(base_temp_c + 12.0))
    elif profile_name == "sudden_hot_39":
        # Starts at 28 C, jumps to 39 C at t = 150 s
        return np.where(t < 150.0, 28.0, 39.0)
    elif profile_name == "ramp_hot":
        return float(base_temp_c) + 12.0 * np.clip(t / 600.0, 0.0, 1.0)
    else:
        raise ValueError(f"Unknown ambient profile: {profile_name}")


class IntegratedOpticalThermalSimulator:
    """
    Coupled electro-optical-thermal-battery simulator connecting Phase 2A optical
    dosimetry with Phase 2B dynamic/predictive thermal control.
    """

    STRATEGIES = (
        "passive",
        "constant_active",
        "reactive",
        "predictive_thermal",
        "integrated_optical_thermal",
    )

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.p2a = params["phase2a"]
        self.p2b = params["phase2b"]

        self.battery = BatteryPackModel(params)
        self.elec = ElectricalModel(params)
        self.opt = OpticalModel(params)
        self.plant_therm = ThermalModel(params)

        self.z_min_mm, self.z_max_mm = [float(x) for x in self.p2a["working_distance_bounds_mm"]["value"]]
        self.dt_s = val(self.p2a, "control_dt_s")
        self.max_duration_s = val(self.p2a, "max_exposure_duration_s")
        self.default_target_j_cm2 = val(self.p2a, "target_fluence_research_j_cm2")
        self.ctrl_min_frac = val(self.p2a, "ctrl_min_dim_fraction")

        self.t_hs_limit_c = val(self.p2b, "t_hs_limit_c")
        self.t_j_limit_c = val(self.p2b, "t_j_limit_c")
        self.t_air_limit_c = val(self.p2b, "t_air_limit_c")

        self._geom_cache: Dict[Tuple[str, str, float, float, float], Dict[str, Any]] = {}

    def _get_unit_geometry(
        self,
        mode: str,
        positions: Dict[str, np.ndarray],
        layout_tag: str,
        z_mm: float,
        pitch_mm: float = 8.0,
        grid_n: int = 81,
    ) -> Dict[str, Any]:
        z_key = round(float(z_mm), 3)
        p_key = round(float(pitch_mm), 3)
        cache_key = (mode, layout_tag, p_key, z_key, float(grid_n))
        if cache_key in self._geom_cache:
            return self._geom_cache[cache_key]

        ang_r = val(self.params["leds"]["red_660"], "viewing_angle_deg")
        ang_n = val(self.params["leds"]["nir_850"], "viewing_angle_deg")
        ang_b = val(self.params["leds"]["blue_450"], "viewing_angle_deg")
        half = self.opt.mask_size_mm / 2.0

        if mode == "mode1":
            TX, TY, ur = self.opt.irradiance_map(positions["red_18"], 1.0, ang_r, z_key, grid_n=grid_n)
            _, _, un = self.opt.irradiance_map(positions["nir_18"], 1.0, ang_n, z_key, grid_n=grid_n)
            mask = (np.abs(TX) <= half) & (np.abs(TY) <= half)
            res = {
                "mean_unit_r": float(np.mean(ur[mask])),
                "mean_unit_n": float(np.mean(un[mask])),
                "mean_unit_b": 0.0,
            }
        else:
            TX, TY, ub = self.opt.irradiance_map(positions["all_36"], 1.0, ang_b, z_key, grid_n=grid_n)
            mask = (np.abs(TX) <= half) & (np.abs(TY) <= half)
            res = {
                "mean_unit_r": 0.0,
                "mean_unit_n": 0.0,
                "mean_unit_b": float(np.mean(ub[mask])),
            }

        self._geom_cache[cache_key] = res
        return res

    def _instantaneous_irradiance_mean(
        self,
        mode: str,
        geom: Dict[str, Any],
        op: Dict[str, Any],
        flux_scale_r: float = 1.0,
        flux_scale_n: float = 1.0,
        flux_scale_b: float = 1.0,
    ) -> Tuple[float, float, float, float]:
        if mode == "mode1":
            er = op["phi_red_1_w"] * flux_scale_r * geom["mean_unit_r"]
            en = op["phi_nir_1_w"] * flux_scale_n * geom["mean_unit_n"]
            return er + en, er, en, 0.0
        eb = op["phi_blue_1_w"] * flux_scale_b * geom["mean_unit_b"]
        return eb, 0.0, 0.0, eb

    def _desired_optical_current(
        self,
        mode: str,
        z_meas_mm: float,
        positions: Dict[str, np.ndarray],
        layout_tag: str,
        pitch_mm: float,
        v_batt_v: float,
        t_j_obs_c: float,
        e_ref_mw_cm2: float,
        i_upper_a: float,
        i_min_a: float,
        grid_n: int = 81,
    ) -> float:
        """Compute Phase 2A optical setpoint I_des matching nominal irradiance at close z."""
        if i_upper_a <= i_min_a:
            return float(i_upper_a)
        geom = self._get_unit_geometry(mode, positions, layout_tag, z_meas_mm, pitch_mm=pitch_mm, grid_n=grid_n)

        def eval_e(i_try: float) -> float:
            op = self.elec.evaluate_mode_at_operating_point(mode, i_try, v_batt_v, t_j_c=t_j_obs_c)
            e_tot, _, _, _ = self._instantaneous_irradiance_mean(mode, geom, op)
            return e_tot

        if eval_e(i_upper_a) <= e_ref_mw_cm2:
            return float(i_upper_a)
        if eval_e(i_min_a) >= e_ref_mw_cm2:
            return float(i_min_a)
        try:
            sol = brentq(lambda x: eval_e(x) - e_ref_mw_cm2, i_min_a, i_upper_a, xtol=1e-4)
            return float(np.clip(sol, i_min_a, i_upper_a))
        except ValueError:
            return float(i_upper_a)

    def _build_controller(
        self,
        strategy: str,
        horizon_s: Optional[float] = None,
        force_optimizer_failure: bool = False,
    ):
        if strategy == "passive":
            return PassiveThermalController(self.params)
        elif strategy == "constant_active":
            return ConstantActiveThermalController(self.params)
        elif strategy == "reactive":
            return ReactiveThresholdThermalController(self.params)
        elif strategy in ("predictive_thermal", "integrated_optical_thermal"):
            return PredictiveThermalController(
                self.params,
                horizon_s=horizon_s,
                force_optimizer_failure=force_optimizer_failure,
            )
        else:
            raise ValueError(f"Unknown thermal strategy: {strategy}")

    def run_episode(
        self,
        strategy: str,
        mode: str = "mode1",
        layout: str = "checkerboard",
        positions: Optional[Dict[str, np.ndarray]] = None,
        layout_tag: Optional[str] = None,
        pitch_mm: Optional[float] = None,
        z_nom_mm: Optional[float] = None,
        z_profile: Optional[np.ndarray] = None,
        distance_profile_name: str = "constant",
        t_amb_profile: Optional[np.ndarray] = None,
        ambient_profile_name: str = "constant",
        t_amb_base_c: float = 25.0,
        target_fluence_j_cm2: Optional[float] = None,
        continuous_mode: bool = False,
        continuous_duration_s: float = 3600.0,
        n_cycles: int = 1,
        rest_between_cycles_s: float = 120.0,
        initial_soc: float = 0.85,
        soc_floor: Optional[float] = None,
        perturbations: Optional[ThermalPlantPerturbations] = None,
        horizon_s: Optional[float] = None,
        force_optimizer_failure: bool = False,
        seed: int = 20261215,
        grid_n: int = 61,
    ) -> Dict[str, Any]:
        """
        Execute coupled opto-electro-thermal simulation for a specified control strategy.
        Supports:
        - Single session (`n_cycles=1`, finite fluence target)
        - Repeated sessions (`n_cycles > 1` separated by idle cooling intervals)
        - Continuous steady-stress mode (`continuous_mode=True`)
        """
        t_wall_0 = time.perf_counter()
        if strategy not in self.STRATEGIES:
            raise ValueError(f"Unsupported strategy {strategy}")

        pert = perturbations if perturbations is not None else ThermalPlantPerturbations()
        rng = np.random.default_rng(seed + 313)

        p_mm = val(self.params["optical_geometry"], "pitch_mm") if pitch_mm is None else float(pitch_mm)
        z_ref_mm = val(self.params["optical_geometry"], "working_distance_mm") if z_nom_mm is None else float(z_nom_mm)
        if positions is None:
            positions = self.opt.generate_led_positions(layout, pitch_mm=p_mm)
            tag = layout if layout_tag is None else layout_tag
        else:
            tag = "custom" if layout_tag is None else layout_tag

        dt_s = self.dt_s
        max_sim_s = float(continuous_duration_s) if continuous_mode else float(self.max_duration_s * max(1, n_cycles))
        max_steps = int(round(max_sim_s / dt_s))

        if z_profile is None:
            z_profile = generate_distance_profile(
                distance_profile_name, max_steps + 1, dt_s=dt_s, z_nom_mm=z_ref_mm,
                seed=seed, z_min_mm=self.z_min_mm, z_max_mm=self.z_max_mm
            )
        elif len(z_profile) < max_steps + 1:
            z_profile = np.concatenate([z_profile, np.full((max_steps + 1) - len(z_profile), z_profile[-1])])

        if t_amb_profile is None:
            t_amb_profile = generate_ambient_profile(
                ambient_profile_name, max_steps + 1, dt_s=dt_s, base_temp_c=t_amb_base_c
            )
        elif len(t_amb_profile) < max_steps + 1:
            t_amb_profile = np.concatenate([t_amb_profile, np.full((max_steps + 1) - len(t_amb_profile), t_amb_profile[-1])])

        target_h_per_cycle = float(self.default_target_j_cm2 if target_fluence_j_cm2 is None else target_fluence_j_cm2)
        total_target_h = target_h_per_cycle * n_cycles

        # Nominal optical reference at (z_ref_mm, 25 C, I_hw)
        v_rail = (
            val(self.params["drivers"], "mode1_boost_v_out_v")
            if mode == "mode1"
            else val(self.params["drivers"], "mode2_blue_boost_v_out_v")
        )
        geom_ref = self._get_unit_geometry(mode, positions, tag, z_ref_mm, pitch_mm=p_mm, grid_n=grid_n)
        op_nom = self.elec.evaluate_mode_at_operating_point(mode, self.elec.i_out_bulk, self.battery.v_nom, 25.0)
        e_ref_nom, _, _, _ = self._instantaneous_irradiance_mean(mode, geom_ref, op_nom)
        t_fixed_cycle_s = (target_h_per_cycle * 1000.0) / e_ref_nom

        controller = self._build_controller(strategy, horizon_s=horizon_s, force_optimizer_failure=force_optimizer_failure)

        # True plant state
        soc = float(initial_soc)
        active_soc_floor = self.battery.soc_min_usable if soc_floor is None else float(soc_floor)
        t_j = float(t_amb_profile[0])
        t_hs = float(t_amb_profile[0])
        t_air = float(t_amb_profile[0])

        # Delay buffer for sensor latency (stores true (t_j, t_hs, t_air, t_amb))
        delay_len = max(1, int(pert.sensor_latency_s) + 1)
        sensor_buf = deque([(t_j, t_hs, t_air, float(t_amb_profile[0]))] * delay_len, maxlen=delay_len)

        h_true_total = 0.0
        h_true_red = 0.0
        h_true_nir = 0.0
        h_true_blue = 0.0

        h_cycle_est = 0.0
        h_cycle_true = 0.0
        cycle_idx = 0
        in_rest = False
        rest_rem_s = 0.0
        cycle_active_elapsed_s = 0.0

        e_led_wh = 0.0
        e_fan_wh = 0.0
        e_batt_wh = 0.0

        therm_violations = 0
        ilim_violations = 0
        soc_violations = 0
        steps_above_limits = 0
        fallback_count = 0
        max_energy_res_j = 0.0

        pred_hs_errs = []
        pred_j_errs = []
        last_action = None

        rows = []
        termination_reason = "INFEASIBLE_TIMEOUT"
        feasible = False
        cycles_completed = 0

        for step in range(max_steps + 1):
            t_s = step * dt_s
            z_true = float(np.clip(z_profile[step], self.z_min_mm, self.z_max_mm))
            t_amb_true = float(t_amb_profile[step])

            # Check prediction accuracy against previous step's forecast
            if last_action is not None and not in_rest and step > 0:
                pred_hs_errs.append(last_action.pred_t_hs_next_c - t_hs)
                pred_j_errs.append(last_action.pred_t_j_next_c - t_j)

            # Check true plant safety violation / excursion telemetry
            over_lim_now = (t_hs > self.t_hs_limit_c) or (t_j > self.t_j_limit_c) or (t_air > self.t_air_limit_c)
            if over_lim_now:
                steps_above_limits += 1
                therm_violations += 1

            # Update delayed & noisy sensor observations (controller never sees future states)
            sensor_buf.append((t_j, t_hs, t_air, t_amb_true))
            tj_del, ths_del, tair_del, tamb_del = sensor_buf[0]
            sig_t = float(pert.sensor_noise_temp_std_c)
            tj_obs = tj_del + (float(rng.normal(0.0, sig_t)) if sig_t > 0.0 else 0.0)
            ths_obs = ths_del + (float(rng.normal(0.0, sig_t)) if sig_t > 0.0 else 0.0)
            tair_obs = tair_del + (float(rng.normal(0.0, sig_t)) if sig_t > 0.0 else 0.0)
            tamb_obs = tamb_del + (float(rng.normal(0.0, sig_t * 0.5)) if sig_t > 0.0 else 0.0)

            z_meas = z_true + (float(rng.normal(0.0, pert.z_meas_noise_std_mm)) if pert.z_meas_noise_std_mm > 0.0 else 0.0)
            z_meas = float(np.clip(z_meas, self.z_min_mm, self.z_max_mm))

            # Battery voltage check
            i_approx = 2.6 / max(self.battery.v_oc_from_soc(soc), 3.0)
            v_batt_approx = self.battery.terminal_voltage(soc, i_discharge_a=i_approx)

            # End conditions: continuous run, multi-cycle completion, battery depletion, timeout
            if continuous_mode and t_s >= continuous_duration_s:
                termination_reason = "CONTINUOUS_COMPLETED"
                feasible = True
                break
            if soc <= active_soc_floor or v_batt_approx < val(self.params["battery"], "v_cutoff_system_v"):
                soc_violations += 1
                termination_reason = "INFEASIBLE_BATTERY_DEPLETED"
                feasible = False
                break
            if step == max_steps:
                termination_reason = "CONTINUOUS_COMPLETED" if continuous_mode else "INFEASIBLE_TIMEOUT"
                feasible = bool(continuous_mode)
                break

            # Cycle completion checks (when actively illuminating)
            if not continuous_mode and not in_rest:
                if strategy == "integrated_optical_thermal":
                    cycle_done = h_cycle_est >= target_h_per_cycle
                else:
                    cycle_done = cycle_active_elapsed_s >= t_fixed_cycle_s

                if cycle_done:
                    cycles_completed += 1
                    cycle_idx += 1
                    if cycle_idx >= n_cycles:
                        termination_reason = (
                            "TARGET_FLUENCE_REACHED"
                            if strategy == "integrated_optical_thermal"
                            else "FIXED_TIMER_EXPIRED"
                        )
                        feasible = True
                        break
                    else:
                        in_rest = True
                        rest_rem_s = rest_between_cycles_s
                        h_cycle_est = 0.0
                        h_cycle_true = 0.0
                        cycle_active_elapsed_s = 0.0

            # Decide control action (Idle Cooling Rest vs Active Exposure)
            if in_rest:
                i_cmd = 0.0
                # Run active fan during rest if heatsink warm (> 30 C) unless passive/failed
                u_fan_cmd = 0.0 if strategy == "passive" else (0.75 if ths_obs > 30.0 else 0.0)
                if strategy == "constant_active":
                    u_fan_cmd = 1.0 if ths_obs > 30.0 else 0.0
                action_status = "INTER_CYCLE_COOLING"
                solve_ms = 0.0
                last_action = None
            else:
                i_hw = self.elec.i_out_bulk
                i_ilim_cap = 0.992 * self.elec.max_tps61165_current_a(v_batt_approx, v_rail, use_min_ilim=True)
                i_max_allow = min(i_hw, i_ilim_cap)
                i_min_allow = min(i_hw * self.ctrl_min_frac, i_max_allow)

                if strategy == "integrated_optical_thermal":
                    i_des = self._desired_optical_current(
                        mode, z_meas, positions, tag, p_mm, v_batt_approx,
                        tj_obs, e_ref_nom, i_max_allow, i_min_allow, grid_n=grid_n
                    )
                else:
                    i_des = i_max_allow

                action = controller.compute_action(
                    t_j_obs_c=tj_obs, t_hs_obs_c=ths_obs, t_air_obs_c=tair_obs, t_amb_obs_c=tamb_obs,
                    i_des_a=i_des, i_min_a=i_min_allow, i_max_a=i_max_allow,
                    v_batt_v=v_batt_approx, mode=mode, dt_s=dt_s,
                )
                last_action = action
                if action.used_fallback:
                    fallback_count += 1
                solve_ms = action.solve_time_ms
                action_status = action.solver_status

                if action.should_terminate:
                    termination_reason = action.termination_reason
                    feasible = False
                    therm_violations += 1
                    rows.append({
                        "time_s": t_s, "z_mm": z_true, "t_amb_c": t_amb_true,
                        "i_cmd_ma": 0.0, "u_fan": 0.0, "v_batt_v": v_batt_approx, "soc": soc,
                        "t_j_c": t_j, "t_hs_c": t_hs, "t_air_c": t_air,
                        "e_tot_mw_cm2": 0.0, "h_tot_j_cm2": h_true_total,
                        "h_red_j_cm2": h_true_red, "h_nir_j_cm2": h_true_nir, "h_blue_j_cm2": h_true_blue,
                        "p_batt_w": 0.0, "p_fan_batt_w": 0.0, "solver_status": action.termination_reason,
                    })
                    break

                i_cmd = action.i_led_a
                u_fan_cmd = action.fan_speed_frac

            # Evaluate actual Plant cooling health at t_s
            fan_health_now = pert.fan_health
            if pert.fan_fail_at_s is not None and t_s >= pert.fan_fail_at_s:
                fan_health_now = 0.0

            p_fan_batt, _, p_fan_encl_loss = self.plant_therm.fan_electrical_power_w(
                u_fan_cmd, fan_health=fan_health_now, fan_stalled_draw=pert.fan_stalled_draw
            )

            # Evaluate true electro-optical point
            if i_cmd > 0.0:
                op = self.elec.evaluate_mode_at_operating_point(
                    mode, i_cmd, v_batt_approx, t_j_c=t_j,
                    fan_power_batt_w=p_fan_batt, fan_power_loss_w=p_fan_encl_loss,
                )
                v_batt = self.battery.terminal_voltage(soc, i_discharge_a=op["i_batt_a"])
                op = self.elec.evaluate_mode_at_operating_point(
                    mode, i_cmd, v_batt, t_j_c=t_j,
                    fan_power_batt_w=p_fan_batt, fan_power_loss_w=p_fan_encl_loss,
                )
                if not op["within_min_ilim"]:
                    ilim_violations += 1
            else:
                v_batt = self.battery.terminal_voltage(soc, i_discharge_a=p_fan_batt / max(v_batt_approx, 3.0))
                op = {
                    "p_led_w": 0.0, "p_th_leds_w": 0.0, "p_encl_w": p_fan_encl_loss,
                    "phi_red_1_w": 0.0, "phi_nir_1_w": 0.0, "phi_blue_1_w": 0.0,
                    "p_fan_batt_w": p_fan_batt, "p_sys_batt_w": p_fan_batt,
                    "i_batt_a": p_fan_batt / max(v_batt, 2.5), "i_peak_a": 0.0, "within_min_ilim": True,
                }

            geom_true = self._get_unit_geometry(mode, positions, tag, z_true, pitch_mm=p_mm, grid_n=grid_n)
            e_tot_1, e_r_1, e_n_1, e_b_1 = self._instantaneous_irradiance_mean(
                mode, geom_true, op,
                flux_scale_r=pert.flux_scale_r, flux_scale_n=pert.flux_scale_n, flux_scale_b=pert.flux_scale_b
            )
            # Controller estimated irradiance uses observed z_meas, T_j_obs, nominal flux
            if i_cmd > 0.0:
                geom_meas = self._get_unit_geometry(mode, positions, tag, z_meas, pitch_mm=p_mm, grid_n=grid_n)
                op_est = self.elec.evaluate_mode_at_operating_point(mode, i_cmd, v_batt, t_j_c=tj_obs)
                e_est_1, _, _, _ = self._instantaneous_irradiance_mean(mode, geom_meas, op_est)
            else:
                e_est_1 = 0.0

            rows.append({
                "time_s": t_s, "z_mm": z_true, "t_amb_c": t_amb_true,
                "i_cmd_ma": i_cmd * 1000.0, "u_fan": u_fan_cmd, "v_batt_v": v_batt, "soc": soc,
                "t_j_c": t_j, "t_hs_c": t_hs, "t_air_c": t_air,
                "e_tot_mw_cm2": e_tot_1, "h_tot_j_cm2": h_true_total,
                "h_red_j_cm2": h_true_red, "h_nir_j_cm2": h_true_nir, "h_blue_j_cm2": h_true_blue,
                "p_batt_w": op["p_sys_batt_w"], "p_fan_batt_w": p_fan_batt, "solver_status": action_status,
            })

            # Step duration (handle rest boundary or fixed timer boundary cleanly)
            dt_step = dt_s
            if not continuous_mode:
                if in_rest and dt_step > rest_rem_s:
                    dt_step = max(1e-6, rest_rem_s)
                elif (not in_rest) and (strategy != "integrated_optical_thermal") and (cycle_active_elapsed_s + dt_step > t_fixed_cycle_s):
                    dt_step = max(1e-6, t_fixed_cycle_s - cycle_active_elapsed_s)

            # Advance Plant 3-node RK4 dynamics
            step_res = self.plant_therm.step_rk4_variable(
                t_j, t_hs, t_air, op["p_th_leds_w"], op["p_encl_w"], t_amb_true,
                dt_s=dt_step, fan_speed_frac=u_fan_cmd, mode=mode,
                fan_health=fan_health_now, ventilation_factor=pert.ventilation_factor,
                r_th_scale=pert.r_th_scale, c_th_scale=pert.c_th_scale, n_substeps=10,
            )
            max_energy_res_j = max(max_energy_res_j, abs(step_res["energy_residual_j"]))

            # Integrate battery & LED/fan energy [Wh]
            de_led = op["p_led_w"] * (dt_step / 3600.0)
            de_fan = p_fan_batt * (dt_step / 3600.0)
            de_tot = op["p_sys_batt_w"] * (dt_step / 3600.0)
            e_led_wh += de_led
            e_fan_wh += de_fan
            e_batt_wh += de_tot
            soc = max(0.0, soc - de_tot / self.battery.e_nom_wh)

            t_j_next = step_res["t_j_c"]
            t_hs_next = step_res["t_hs_c"]
            t_air_next = step_res["t_air_c"]

            # Trapezoidal optical fluence integration over [t_s, t_s + dt_step]
            if i_cmd > 0.0 and not in_rest:
                z_next = float(np.clip(z_profile[min(step + 1, len(z_profile) - 1)], self.z_min_mm, self.z_max_mm))
                op_2 = self.elec.evaluate_mode_at_operating_point(mode, i_cmd, v_batt, t_j_c=t_j_next)
                geom_2 = self._get_unit_geometry(mode, positions, tag, z_next, pitch_mm=p_mm, grid_n=grid_n)
                e_tot_2, e_r_2, e_n_2, e_b_2 = self._instantaneous_irradiance_mean(
                    mode, geom_2, op_2,
                    flux_scale_r=pert.flux_scale_r, flux_scale_n=pert.flux_scale_n, flux_scale_b=pert.flux_scale_b
                )
                e_est_2, _, _, _ = self._instantaneous_irradiance_mean(mode, geom_meas, op_est)

                dh_true = 0.5 * (e_tot_1 + e_tot_2) * 1e-3 * dt_step
                h_true_total += dh_true
                h_cycle_true += dh_true
                h_true_red += 0.5 * (e_r_1 + e_r_2) * 1e-3 * dt_step
                h_true_nir += 0.5 * (e_n_1 + e_n_2) * 1e-3 * dt_step
                h_true_blue += 0.5 * (e_b_1 + e_b_2) * 1e-3 * dt_step
                h_cycle_est += 0.5 * (e_est_1 + e_est_2) * 1e-3 * dt_step
                cycle_active_elapsed_s += dt_step

            if in_rest:
                rest_rem_s -= dt_step
                if rest_rem_s <= 1e-6:
                    in_rest = False

            t_j, t_hs, t_air = t_j_next, t_hs_next, t_air_next

            # Check immediate cycle finish at step end for single/multi-cycle
            if not continuous_mode and not in_rest:
                done_now = (
                    (h_cycle_est >= target_h_per_cycle)
                    if strategy == "integrated_optical_thermal"
                    else (cycle_active_elapsed_s >= t_fixed_cycle_s - 1e-9)
                )
                if done_now:
                    cycles_completed += 1
                    cycle_idx += 1
                    if cycle_idx >= n_cycles:
                        rows.append({
                            "time_s": t_s + dt_step, "z_mm": z_true, "t_amb_c": t_amb_true,
                            "i_cmd_ma": i_cmd * 1000.0, "u_fan": u_fan_cmd, "v_batt_v": v_batt, "soc": soc,
                            "t_j_c": t_j, "t_hs_c": t_hs, "t_air_c": t_air,
                            "e_tot_mw_cm2": e_tot_1, "h_tot_j_cm2": h_true_total,
                            "h_red_j_cm2": h_true_red, "h_nir_j_cm2": h_true_nir, "h_blue_j_cm2": h_true_blue,
                            "p_batt_w": op["p_sys_batt_w"], "p_fan_batt_w": p_fan_batt, "solver_status": "DONE",
                        })
                        termination_reason = (
                            "TARGET_FLUENCE_REACHED"
                            if strategy == "integrated_optical_thermal"
                            else "FIXED_TIMER_EXPIRED"
                        )
                        feasible = True
                        break
                    else:
                        in_rest = True
                        rest_rem_s = rest_between_cycles_s
                        h_cycle_est = 0.0
                        h_cycle_true = 0.0
                        cycle_active_elapsed_s = 0.0

        df_ts = pd.DataFrame(rows)
        wall_ms = (time.perf_counter() - t_wall_0) * 1000.0

        max_tj = float(df_ts["t_j_c"].max()) if len(df_ts) else t_j
        max_ths = float(df_ts["t_hs_c"].max()) if len(df_ts) else t_hs
        max_tair = float(df_ts["t_air_c"].max()) if len(df_ts) else t_air
        overshoot_hs = max(0.0, max_ths - self.t_hs_limit_c)

        final_time_s = float(df_ts["time_s"].iloc[-1]) if len(df_ts) else 0.0
        fluence_err_pct = ((h_true_total - total_target_h) / total_target_h * 100.0) if not continuous_mode else 0.0

        pred_hs_rmse = float(np.sqrt(np.mean(np.square(pred_hs_errs)))) if pred_hs_errs else 0.0
        pred_hs_mae = float(np.mean(np.abs(pred_hs_errs))) if pred_hs_errs else 0.0
        pred_j_rmse = float(np.sqrt(np.mean(np.square(pred_j_errs)))) if pred_j_errs else 0.0

        return {
            "strategy": strategy,
            "mode": mode,
            "geometry_tag": tag,
            "pitch_mm": p_mm,
            "working_distance_mm": z_ref_mm,
            "t_amb_base_c": float(t_amb_base_c),
            "target_fluence_j_cm2": float(total_target_h),
            "achieved_fluence_j_cm2": float(h_true_total),
            "achieved_red_j_cm2": float(h_true_red),
            "achieved_nir_j_cm2": float(h_true_nir),
            "achieved_blue_j_cm2": float(h_true_blue),
            "fluence_error_pct": float(fluence_err_pct),
            "abs_fluence_error_pct": float(abs(fluence_err_pct)),
            "completion_time_s": float(final_time_s),
            "completion_time_min": float(final_time_s / 60.0),
            "cycles_completed": int(cycles_completed),
            "max_t_j_c": max_tj,
            "max_t_hs_c": max_ths,
            "max_t_air_c": max_tair,
            "t_hs_overshoot_c": float(overshoot_hs),
            "time_above_limits_s": float(steps_above_limits * dt_s),
            "thermal_violations": int(therm_violations),
            "ilim_violations": int(ilim_violations),
            "soc_violations": int(soc_violations),
            "total_violations": int(therm_violations + ilim_violations + soc_violations),
            "led_energy_wh": float(e_led_wh),
            "fan_energy_wh": float(e_fan_wh),
            "total_battery_energy_wh": float(e_batt_wh),
            "pred_t_hs_rmse_c": pred_hs_rmse,
            "pred_t_hs_mae_c": pred_hs_mae,
            "pred_t_j_rmse_c": pred_j_rmse,
            "fallback_count": int(fallback_count),
            "max_thermal_residual_j": float(max_energy_res_j),
            "feasible": bool(feasible),
            "termination_reason": termination_reason,
            "cpu_exec_time_ms": float(wall_ms),
            "timeseries": df_ts,
        }
