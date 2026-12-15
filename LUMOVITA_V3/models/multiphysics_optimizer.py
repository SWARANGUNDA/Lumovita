"""Phase 3: Integrated Multiphysics Optimizer (LUMOVITA V3.0).

Unifies optical geometry (wavelength-fair checkerboard L-BFGS-B), adaptive optical
dosimetry (distance + TPS61165 I_LIM), predictive two-tier thermal management, and
energy-aware solar scheduling into one modular evaluator across Configurations A-E:
  A: Corrected Phase 1 baseline (8.0 mm, 50.0 mm, constant active fan, fixed timer)
  B: Optical geometry optimized (wavelength-fair pitch=13.248 mm, z=20.0 mm, const fan, fixed)
  C: Adaptive optical controller (8.0 mm, 50.0 mm, distance-adaptive + const fan)
  D: Integrated optical-thermal controller (8.0 mm, 50.0 mm, distance-adaptive + predictive fan)
  E: Integrated optical-thermal-energy controller (13.248 mm, 20.0 mm, adaptive + MPC + energy)

Evaluates explicit normalized weighted objective sweeps across [0, 1] weights while
strictly noting that weighted-sum scalarization finds convex trade-off compromises,
not guaranteed non-convex global Pareto completeness.
"""

from typing import Dict, Any, List
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .config_loader import load_parameters
from .optical_optimizer import OpticalArrayOptimizer
from .adaptive_dosimetry import AdaptiveDosimetrySimulator
from .integrated_optical_thermal import IntegratedOpticalThermalSimulator, ThermalPlantPerturbations
from .energy_manager import EnergyManager


class MultiphysicsOptimizer:
    """Coordinated Optical-Thermal-Electrical-Solar System Evaluator & SciPy Optimizer."""

    def __init__(self, params: Dict[str, Any] = None):
        self.params = load_parameters() if params is None else params
        self.opt_eng = OpticalArrayOptimizer(self.params)
        self.adp_sim = AdaptiveDosimetrySimulator(self.params)
        self.ith_sim = IntegratedOpticalThermalSimulator(self.params)
        self.em = EnergyManager(self.params)
        self.seed = int(self.params["metadata"]["random_seed"])

    def solve_weighted_geometry_sweep(self, weight_tuples: List[tuple] = None) -> pd.DataFrame:
        """
        Optimize checkerboard (pitch_mm, z_mm) for explicit normalized weight tuples:
          w = (w_unif, w_energy, w_therm_margin) summing to 1.0
        """
        if weight_tuples is None:
            weight_tuples = [
                (0.70, 0.20, 0.10),
                (0.50, 0.35, 0.15),
                (0.34, 0.33, 0.33),
                (0.20, 0.65, 0.15),
                (0.10, 0.20, 0.70),
            ]
        rows = []
        for wu, we, wt in weight_tuples:
            def obj(x: np.ndarray) -> float:
                p_val, z_val = float(x[0]), float(x[1])
                pos = self.opt_eng.opt.generate_led_positions("checkerboard", pitch_mm=p_val)
                res = self.opt_eng.opt.evaluate_configuration(
                    pos,
                    self.opt_eng.op_m1["phi_red_1_w"],
                    self.opt_eng.op_m1["phi_nir_1_w"],
                    self.opt_eng.op_m2["phi_blue_1_w"],
                    z_mm=z_val,
                    grid_n=41,
                )
                cv_worst = max(res["stats_mode1"]["cv_pct"], res["stats_red"]["cv_pct"], res["stats_nir"]["cv_pct"])
                t_4j = 4000.0 / res["stats_mode1"]["mean_irradiance_mw_cm2"]
                e_wh = self.opt_eng.op_m1["p_sys_batt_w"] * (t_4j / 3600.0)
                # Thermal margin proxy: passive energy * exposure time penalty relative to nominal 0.637 Wh
                return wu * (cv_worst / 7.95) + we * (e_wh / 0.637) + wt * ((e_wh / 0.637) * (1.0 + 0.15 * max(0.0, t_4j / 680.0 - 1.0)))

            sol = minimize(
                obj, x0=np.array([11.0, 28.0]), method="L-BFGS-B",
                bounds=[(4.5, 16.0), (20.0, 150.0)],
                options={"ftol": 1e-6, "maxiter": 40},
            )
            p_o, z_o = float(sol.x[0]), float(sol.x[1])
            pos_o = self.opt_eng.opt.generate_led_positions("checkerboard", pitch_mm=p_o)
            ev = self.opt_eng.evaluate_mode1_and_mode2(pos_o, f"w_({wu:.2f},{we:.2f},{wt:.2f})", p_o, z_o, grid_n=81)
            ev.pop("_eval_raw")
            ev["w_uniformity"] = wu
            ev["w_energy"] = we
            ev["w_thermal"] = wt
            ev["worst_channel_cv_pct"] = max(ev["m1_cv_pct"], ev["red_cv_pct"], ev["nir_cv_pct"])
            ev["scipy_success"] = bool(sol.success)
            rows.append(ev)
        return pd.DataFrame(rows)

    def evaluate_five_configurations(self, p_opt: float = 13.248, z_opt: float = 20.0) -> pd.DataFrame:
        """Compare Configurations A, B, C, D, and E under stressed 35 C + step(+30mm) condition & annual solar."""
        pert = ThermalPlantPerturbations(sensor_noise_temp_std_c=0.4, sensor_latency_s=3)
        df_yr = self.em.solar.load_nasa_power_hourly()

        pos_opt = self.opt_eng.opt.generate_led_positions("checkerboard", pitch_mm=p_opt)
        ev_opt = self.opt_eng.evaluate_mode1_and_mode2(pos_opt, "opt", p_opt, z_opt, grid_n=81)
        fair_cv = max(ev_opt["m1_cv_pct"], ev_opt["red_cv_pct"], ev_opt["nir_cv_pct"])

        configs = [
            ("A_Phase1_Baseline", "constant_active", 8.0, 50.0, 7.95, "fixed", 1.0),
            ("B_Optical_Optimized", "constant_active", p_opt, z_opt, fair_cv, "fixed", 1.0),
            ("C_Adaptive_Optical", "adaptive_phase2a", 8.0, 50.0, 7.95, "fixed", 1.0),
            ("D_Integrated_Opt_Thermal", "integrated_optical_thermal", 8.0, 50.0, 7.95, "battery_aware", 1.0),
            ("E_Integrated_Opt_Th_Energy", "integrated_optical_thermal", p_opt, z_opt, fair_cv, "adaptive_solar", 0.68),
        ]

        rows = []
        for cid, ctrl, p_val, z_val, cv_val, sol_pol, ann_factor in configs:
            z_traj = np.where(np.arange(3601) < 180.0, z_val, np.minimum(150.0, z_val + 30.0))
            if ctrl == "adaptive_phase2a":
                r = self.adp_sim.run_episode(
                    "adaptive", z_profile=z_traj, profile_name="step_increase",
                    t_amb_c=35.0, active_cooling=True, seed=self.seed, grid_n=41
                )
                r.pop("timeseries")
                row = {
                    "config_id": cid, "pitch_mm": p_val, "z_init_mm": z_val, "worst_ch_cv_pct": cv_val,
                    "max_t_hs_c": r["max_t_hs_c"], "max_t_j_c": r["max_t_j_c"],
                    "achieved_fluence_j_cm2": r["achieved_fluence_j_cm2"],
                    "fluence_error_pct": r["fluence_error_pct"], "abs_fluence_error_pct": r["abs_fluence_error_pct"],
                    "session_energy_wh": r["energy_consumed_wh"], "fan_energy_wh": 0.65217 * (r["completion_time_s"]/3600.0),
                    "completion_time_min": r["completion_time_min"], "feasible": r["feasible"],
                    "termination_reason": r["termination_reason"],
                }
            else:
                r = self.ith_sim.run_episode(
                    strategy=ctrl, pitch_mm=p_val, z_nom_mm=z_val, z_profile=z_traj,
                    t_amb_base_c=35.0, perturbations=pert, seed=self.seed, grid_n=41,
                )
                r.pop("timeseries")
                row = {
                    "config_id": cid, "pitch_mm": p_val, "z_init_mm": z_val, "worst_ch_cv_pct": cv_val,
                    "max_t_hs_c": r["max_t_hs_c"], "max_t_j_c": r["max_t_j_c"],
                    "achieved_fluence_j_cm2": r["achieved_fluence_j_cm2"],
                    "fluence_error_pct": r["fluence_error_pct"], "abs_fluence_error_pct": r["abs_fluence_error_pct"],
                    "session_energy_wh": r["total_battery_energy_wh"], "fan_energy_wh": r["fan_energy_wh"],
                    "completion_time_min": r["completion_time_min"], "feasible": r["feasible"],
                    "termination_reason": r["termination_reason"],
                }
            # Annual solar synergy metric at 16 sessions/day
            _, sm_sol = self.em.simulate(df_yr, strategy=sol_pol, target_sessions_per_day=16, initial_soc=0.60)
            row["solar_policy"] = sol_pol
            row["annual_completed_16d"] = sm_sol["completed_exposures"]
            row["annual_infeasible_16d"] = sm_sol["total_infeasible_exposures"]
            row["annual_solar_util_pct"] = sm_sol["solar_utilization_pct"]
            rows.append(row)

        return pd.DataFrame(rows)
