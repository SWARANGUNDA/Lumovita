"""LED Array Geometry Comparison and SciPy Multi-Objective Optical Optimizer (LUMOVITA V3.0 Phase 2A).

Evaluates all five LED array arrangements under identical 36-emitter count,
identical electrical drive current (350.88 mA @ Tj=25 C), and 40x40 mm target mask:
1. Striped (rows 0-2 Red, rows 3-5 NIR)
2. Checkerboard (alternating Red/NIR)
3. Concentric (inner ring vs outer ring)
4. Symmetric wavelength-specific (8-fold octant symmetry balanced by channel)
5. Numerically optimized (seeded discrete wavelength-slot optimization + SciPy continuous
   multi-objective pitch & working-distance optimization)

Also performs Pareto trade-off optimization between spatial irradiance uniformity (CV%)
and battery energy consumption per 4.0 J/cm^2 research incident fluence target.
"""

from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .config_loader import val
from .battery import BatteryPackModel
from .electrical import ElectricalModel
from .optical import OpticalModel


class OpticalArrayOptimizer:
    """Deterministic finite-array optical evaluator and SciPy optimizer."""

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.p2a = params["phase2a"]
        self.battery = BatteryPackModel(params)
        self.elec = ElectricalModel(params)
        self.opt = OpticalModel(params)

        self.pitch_min_mm, self.pitch_max_mm = [
            float(x) for x in self.p2a["pitch_bounds_mm"]["value"]
        ]
        self.z_min_mm, self.z_max_mm = [
            float(x) for x in self.p2a["working_distance_bounds_mm"]["value"]
        ]
        self.target_h_j_cm2 = val(self.p2a, "target_fluence_research_j_cm2")
        self.seed = int(params["metadata"]["random_seed"])

        # Baseline electrical points at 25 C nominal V_batt
        self.op_m1 = self.elec.evaluate_mode_at_operating_point(
            "mode1", self.elec.i_out_bulk, self.battery.v_nom, t_j_c=25.0
        )
        self.op_m2 = self.elec.evaluate_mode_at_operating_point(
            "mode2_blue", self.elec.i_out_bulk, self.battery.v_nom, t_j_c=25.0
        )

    def _grid_coords(self, pitch_mm: float) -> Tuple[np.ndarray, np.ndarray]:
        """Return 6x6 centered coordinate arrays (coords_36, row_idx, col_idx)."""
        rows = int(val(self.params["optical_geometry"], "grid_rows"))
        cols = int(val(self.params["optical_geometry"], "grid_cols"))
        xs = (np.arange(cols) - (cols - 1) / 2.0) * float(pitch_mm)
        ys = (np.arange(rows) - (rows - 1) / 2.0) * float(pitch_mm)
        coords = []
        grid_rc = []
        for r in range(rows):
            for c in range(cols):
                coords.append([xs[c], ys[r]])
                grid_rc.append((r, c))
        return np.array(coords, dtype=float), np.array(grid_rc, dtype=int)

    def build_positions_from_red_mask(
        self, red_mask_36: np.ndarray, pitch_mm: float
    ) -> Dict[str, np.ndarray]:
        """Build position dict matching OpticalModel schema from boolean 36-element Red mask."""
        coords, _ = self._grid_coords(pitch_mm)
        mask = np.asarray(red_mask_36, dtype=bool)
        if mask.shape != (36,) or int(mask.sum()) != 18:
            raise ValueError("red_mask_36 must have length 36 with exactly 18 Red emitters")
        return {
            "all_36": coords,
            "red_18": coords[mask],
            "nir_18": coords[~mask],
        }

    def evaluate_mode1_and_mode2(
        self,
        positions: Dict[str, np.ndarray],
        name: str,
        pitch_mm: float,
        z_mm: float,
        grid_n: int = 81,
    ) -> Dict[str, Any]:
        """Evaluate full Mode 1 (combined, Red, NIR) and Mode 2 (Blue) metrics + energy."""
        res = self.opt.evaluate_configuration(
            positions=positions,
            phi_red_w=self.op_m1["phi_red_1_w"],
            phi_nir_w=self.op_m1["phi_nir_1_w"],
            phi_blue_w=self.op_m2["phi_blue_1_w"],
            z_mm=z_mm,
            grid_n=grid_n,
        )
        m1 = res["stats_mode1"]
        m1_r = res["stats_red"]
        m1_n = res["stats_nir"]
        m2_b = res["stats_blue"]

        # Time and battery energy to deliver research target incident fluence H_target
        t_4j_m1_s = (self.target_h_j_cm2 * 1000.0) / m1["mean_irradiance_mw_cm2"]
        e_4j_m1_wh = self.op_m1["p_sys_batt_w"] * (t_4j_m1_s / 3600.0)

        t_4j_m2_s = (self.target_h_j_cm2 * 1000.0) / m2_b["mean_irradiance_mw_cm2"]
        e_4j_m2_wh = self.op_m2["p_sys_batt_w"] * (t_4j_m2_s / 3600.0)

        return {
            "arrangement": name,
            "pitch_mm": float(pitch_mm),
            "working_distance_mm": float(z_mm),
            "mask_size_mm": float(self.opt.mask_size_mm),
            "m1_mean_mw_cm2": m1["mean_irradiance_mw_cm2"],
            "m1_min_mw_cm2": m1["min_irradiance_mw_cm2"],
            "m1_max_mw_cm2": m1["max_irradiance_mw_cm2"],
            "m1_std_mw_cm2": m1["std_irradiance_mw_cm2"],
            "m1_cv_pct": m1["cv_pct"],
            "m1_uniformity_min_max": m1["uniformity_min_max"],
            "m1_time_4j_s": t_4j_m1_s,
            "m1_energy_4j_wh": e_4j_m1_wh,
            "red_mean_mw_cm2": m1_r["mean_irradiance_mw_cm2"],
            "red_min_mw_cm2": m1_r["min_irradiance_mw_cm2"],
            "red_max_mw_cm2": m1_r["max_irradiance_mw_cm2"],
            "red_cv_pct": m1_r["cv_pct"],
            "red_uniformity_min_max": m1_r["uniformity_min_max"],
            "nir_mean_mw_cm2": m1_n["mean_irradiance_mw_cm2"],
            "nir_min_mw_cm2": m1_n["min_irradiance_mw_cm2"],
            "nir_max_mw_cm2": m1_n["max_irradiance_mw_cm2"],
            "nir_cv_pct": m1_n["cv_pct"],
            "nir_uniformity_min_max": m1_n["uniformity_min_max"],
            "blue_mean_mw_cm2": m2_b["mean_irradiance_mw_cm2"],
            "blue_min_mw_cm2": m2_b["min_irradiance_mw_cm2"],
            "blue_max_mw_cm2": m2_b["max_irradiance_mw_cm2"],
            "blue_cv_pct": m2_b["cv_pct"],
            "blue_uniformity_min_max": m2_b["uniformity_min_max"],
            "blue_time_4j_s": t_4j_m2_s,
            "blue_energy_4j_wh": e_4j_m2_wh,
            "_eval_raw": res,
        }

    def optimize_discrete_wavelength_placement(
        self,
        pitch_mm: float = 8.0,
        z_mm: float = 50.0,
        channel_balance_weight: float = 0.25,
        grid_n: int = 61,
        seed: Optional[int] = None,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Deterministically optimize 18 Red / 18 NIR placements on the 6x6 matrix
        to minimize Mode 1 spatial CV% while also limiting individual channel CV%.
        Uses precomputed single-emitter unit-flux basis vectors for fast exact evaluation
        and 4-quadrant + 8-restarted pairwise swap hill-climbing.
        """
        use_seed = self.seed if seed is None else int(seed)
        rng = np.random.default_rng(use_seed)

        coords, _ = self._grid_coords(pitch_mm)
        ang_r = val(self.params["leds"]["red_660"], "viewing_angle_deg")
        ang_n = val(self.params["leds"]["nir_850"], "viewing_angle_deg")

        # Precompute exact single-emitter Lambertian mask contribution for each of 36 slots
        TX, TY, _ = self.opt.irradiance_map(coords[:1], 1.0, ang_r, z_mm, grid_n=grid_n)
        half = self.opt.mask_size_mm / 2.0
        mask_idx = (np.abs(TX) <= half) & (np.abs(TY) <= half)

        basis_r = []
        basis_n = []
        for idx in range(36):
            _, _, mr = self.opt.irradiance_map(
                coords[idx : idx + 1], self.op_m1["phi_red_1_w"], ang_r, z_mm, grid_n=grid_n
            )
            _, _, mn = self.opt.irradiance_map(
                coords[idx : idx + 1], self.op_m1["phi_nir_1_w"], ang_n, z_mm, grid_n=grid_n
            )
            basis_r.append(mr[mask_idx])
            basis_n.append(mn[mask_idx])
        B_r = np.vstack(basis_r)  # (36, N_mask)
        B_n = np.vstack(basis_n)  # (36, N_mask)

        def score_mask(red_mask: np.ndarray) -> float:
            e_r = np.sum(B_r[red_mask], axis=0)
            e_n = np.sum(B_n[~red_mask], axis=0)
            e_tot = e_r + e_n
            cv_tot = float(np.std(e_tot) / np.mean(e_tot) * 100.0)
            cv_r = float(np.std(e_r) / np.mean(e_r) * 100.0)
            cv_n = float(np.std(e_n) / np.mean(e_n) * 100.0)
            return cv_tot + channel_balance_weight * (0.5 * (cv_r + cv_n))

        # Deterministic initial seeds: standard layouts + seeded random restarts
        base_layouts = []
        for lname in ["checkerboard", "concentric", "symmetric_wavelength", "striped"]:
            pos_l = self.opt.generate_led_positions(lname, pitch_mm=pitch_mm)
            # Match indices back to coords
            is_red = np.zeros(36, dtype=bool)
            for p_r in pos_l["red_18"]:
                dists = np.linalg.norm(coords - p_r, axis=1)
                is_red[int(np.argmin(dists))] = True
            if int(is_red.sum()) == 18:
                base_layouts.append(is_red)

        for _ in range(6):
            perm = np.zeros(36, dtype=bool)
            perm[rng.choice(36, size=18, replace=False)] = True
            base_layouts.append(perm)

        best_mask = None
        best_score = float("inf")

        for start_mask in base_layouts:
            cur = start_mask.copy()
            cur_score = score_mask(cur)
            improved = True
            while improved:
                improved = False
                red_idxs = np.where(cur)[0]
                nir_idxs = np.where(~cur)[0]
                best_pair = None
                local_best = cur_score
                for ri in red_idxs:
                    for ni in nir_idxs:
                        cand = cur.copy()
                        cand[ri] = False
                        cand[ni] = True
                        s = score_mask(cand)
                        if s < local_best - 1e-9:
                            local_best = s
                            best_pair = (ri, ni)
                if best_pair is not None:
                    cur[best_pair[0]] = False
                    cur[best_pair[1]] = True
                    cur_score = local_best
                    improved = True
            if cur_score < best_score:
                best_score = cur_score
                best_mask = cur.copy()

        opt_positions = self.build_positions_from_red_mask(best_mask, pitch_mm=pitch_mm)
        return best_mask, {
            "seed": use_seed,
            "objective_score": best_score,
            "positions": opt_positions,
            "red_indices": np.where(best_mask)[0].tolist(),
        }

    def optimize_continuous_geometry(
        self,
        red_mask_36: np.ndarray,
        weight_uniformity: float = 0.5,
        cv_ref_pct: float = 12.16,
        energy_ref_wh: float = 0.58,
        pitch_init_mm: float = 8.0,
        z_init_mm: float = 50.0,
        grid_n: int = 41,
    ) -> Dict[str, Any]:
        """
        Optimize continuous (pitch_mm, working_distance_mm) via SciPy L-BFGS-B
        for trade-off weight w in [0, 1] between Mode 1 CV% and battery energy per 4 J/cm^2:
          J = w * (CV_pct / cv_ref_pct) + (1 - w) * (E_4J_wh / energy_ref_wh)
        """
        w = float(np.clip(weight_uniformity, 0.0, 1.0))

        def objective(x: np.ndarray) -> float:
            pitch_mm = float(x[0])
            z_mm = float(x[1])
            pos = self.build_positions_from_red_mask(red_mask_36, pitch_mm=pitch_mm)
            res = self.opt.evaluate_configuration(
                pos,
                self.op_m1["phi_red_1_w"],
                self.op_m1["phi_nir_1_w"],
                self.op_m2["phi_blue_1_w"],
                z_mm=z_mm,
                grid_n=grid_n,
            )
            m1 = res["stats_mode1"]
            cv = m1["cv_pct"]
            t_4j = (self.target_h_j_cm2 * 1000.0) / m1["mean_irradiance_mw_cm2"]
            e_wh = self.op_m1["p_sys_batt_w"] * (t_4j / 3600.0)
            return w * (cv / cv_ref_pct) + (1.0 - w) * (e_wh / energy_ref_wh)

        # Multi-start L-BFGS-B for deterministic global robustness across non-convex ridges
        starts = [
            np.array([pitch_init_mm, z_init_mm], dtype=float),
            np.array([10.5, 45.0], dtype=float),
            np.array([6.0, 30.0], dtype=float),
            np.array([12.0, 80.0], dtype=float),
        ]
        bounds = [(self.pitch_min_mm, self.pitch_max_mm), (self.z_min_mm, self.z_max_mm)]

        best_res = None
        for x0 in starts:
            sol = minimize(
                objective,
                x0=x0,
                method="L-BFGS-B",
                bounds=bounds,
                options={"ftol": 1e-8, "maxiter": 60},
            )
            if best_res is None or float(sol.fun) < float(best_res.fun):
                best_res = sol

        p_opt = float(best_res.x[0])
        z_opt = float(best_res.x[1])
        # High-resolution final evaluation on standard grid_n=121
        pos_opt = self.build_positions_from_red_mask(red_mask_36, pitch_mm=p_opt)
        eval_hi = self.evaluate_mode1_and_mode2(
            pos_opt,
            name=f"pareto_w_{w:.2f}",
            pitch_mm=p_opt,
            z_mm=z_opt,
            grid_n=121,
        )
        eval_hi["weight_uniformity"] = w
        eval_hi["scipy_fun"] = float(best_res.fun)
        eval_hi["scipy_success"] = bool(best_res.success)
        eval_hi["scipy_nit"] = int(best_res.nit)
        return eval_hi
