"""Lambertian optical dosimetry, wavelength separation, layout comparison, and grid convergence model."""

from typing import Dict, Any, List, Tuple
import numpy as np

from .config_loader import val


class OpticalModel:
    """Spatial irradiance and incident surface fluence model for LUMOVITA V3.0."""

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.geom = params["optical_geometry"]
        self.leds = params["leds"]

        self.rows = int(val(self.geom, "grid_rows"))
        self.cols = int(val(self.geom, "grid_cols"))
        self.pitch_mm = val(self.geom, "pitch_mm")
        self.z_nom_mm = val(self.geom, "working_distance_mm")
        self.mask_size_mm = val(self.geom, "target_mask_size_mm")
        self.grid_n = int(val(self.geom, "grid_resolution_n"))
        self.fluence_lo = val(self.geom, "reference_fluence_low_j_cm2")
        self.fluence_hi = val(self.geom, "reference_fluence_high_j_cm2")

    @staticmethod
    def lambertian_order(viewing_angle_deg: float) -> float:
        """Compute Lambertian exponent m = -ln(2) / ln(cos(theta_1/2))."""
        half_rad = np.deg2rad(viewing_angle_deg / 2.0)
        return float(-np.log(2.0) / np.log(np.cos(half_rad)))

    def generate_led_positions(
        self, layout: str = "checkerboard", pitch_mm: float = None
    ) -> Dict[str, np.ndarray]:
        """
        Return 2D coordinates (mm) for Red (18), NIR (18), and Blue (36).
        Supported layouts (all on equivalent 6x6 footprint):
        - 'checkerboard': (r + c) % 2 == 0 -> Red, == 1 -> NIR (symmetric centered centroids).
        - 'striped': flattened index [0::2] -> Red, [1::2] -> NIR (legacy V2.0 +/-4mm X-skew).
        - 'concentric': inner 18 closest to center (0,0) -> Red, outer 18 perimeter -> NIR.
        - 'symmetric_wavelength': perimeter-compensated assignment (lower-flux NIR inner 18,
          higher-flux Red outer 18 perimeter) with zero centroid offset for both channels.
        """
        p = pitch_mm if pitch_mm is not None else self.pitch_mm
        half_span = (self.cols - 1) * p / 2.0
        xs = np.linspace(-half_span, half_span, self.cols)
        ys = np.linspace(-half_span, half_span, self.rows)

        all_pos = []
        grid_meta = []
        for r, y_val in enumerate(ys):
            for c, x_val in enumerate(xs):
                idx = r * self.cols + c
                all_pos.append([x_val, y_val])
                grid_meta.append((r, c, idx, x_val, y_val, x_val**2 + y_val**2))

        red_pos = []
        nir_pos = []

        if layout in ("checkerboard", "striped"):
            for r, c, idx, x_val, y_val, _ in grid_meta:
                is_red = ((r + c) % 2 == 0) if layout == "checkerboard" else ((idx % 2) == 0)
                (red_pos if is_red else nir_pos).append([x_val, y_val])
        elif layout in ("concentric", "symmetric_wavelength"):
            # Select inner 4x4 (16 emitters) + 2 antipodal edge emitters (r=0,c=2) & (r=5,c=3) -> 18 emitters, exact (0,0) centroid
            inner_indices = set()
            for r, c, idx, x_val, y_val, _ in grid_meta:
                if (1 <= r <= 4 and 1 <= c <= 4) or (r == 0 and c == 2) or (r == 5 and c == 3):
                    inner_indices.add(idx)
            for r, c, idx, x_val, y_val, _ in grid_meta:
                in_core = idx in inner_indices
                is_red = in_core if layout == "concentric" else (not in_core)
                (red_pos if is_red else nir_pos).append([x_val, y_val])
        else:
            raise ValueError(f"Unknown layout: {layout}")

        return {
            "all_36": np.array(all_pos, dtype=float),
            "red_18": np.array(red_pos, dtype=float),
            "nir_18": np.array(nir_pos, dtype=float),
        }

    def irradiance_map(
        self,
        emitter_pos_mm: np.ndarray,
        phi_e_per_led_w: float,
        viewing_angle_deg: float,
        z_mm: float,
        plane_span_mm: float = 60.0,
        grid_n: int = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Compute incident surface irradiance E(x, y, z) in mW/cm^2 via generalized Lambertian law:
        I(theta) = ((m + 1) / (2*pi)) * Phi_e * cos^m(theta)
        E = I(theta) * cos(theta) / R^2 = ((m + 1)/(2*pi)) * Phi_e * z^(m+1) / R^(m+3)
        Unit conversion: 1 W/m^2 = 0.1 mW/cm^2.
        """
        n = grid_n or self.grid_n
        half = plane_span_mm / 2.0
        tx = np.linspace(-half, half, n)
        ty = np.linspace(-half, half, n)
        TX, TY = np.meshgrid(tx, ty)

        z_m = z_mm * 1e-3
        m = self.lambertian_order(viewing_angle_deg)
        i_0 = ((m + 1.0) / (2.0 * np.pi)) * phi_e_per_led_w

        e_w_m2 = np.zeros_like(TX)
        for px_mm, py_mm in emitter_pos_mm:
            dx = (TX - px_mm) * 1e-3
            dy = (TY - py_mm) * 1e-3
            r_sq = dx**2 + dy**2 + z_m**2
            e_w_m2 += i_0 * (z_m ** (m + 1.0)) / (r_sq ** ((m + 3.0) / 2.0))

        e_mw_cm2 = e_w_m2 * 0.1
        return TX, TY, e_mw_cm2

    def mask_statistics(
        self, TX: np.ndarray, TY: np.ndarray, E_mw_cm2: np.ndarray, mask_size_mm: float = None
    ) -> Dict[str, float]:
        """Evaluate mean, max, min, std, CV (%), uniformity U=min/max, and incident fluence times."""
        half_m = (mask_size_mm or self.mask_size_mm) / 2.0
        mask = (np.abs(TX) <= half_m) & (np.abs(TY) <= half_m)
        sub = E_mw_cm2[mask]

        mean_e = float(np.mean(sub))
        max_e = float(np.max(sub))
        min_e = float(np.min(sub))
        std_e = float(np.std(sub))
        cv_pct = (std_e / mean_e) * 100.0 if mean_e > 0 else 0.0
        u_ratio = min_e / max_e if max_e > 0 else 0.0

        # Incident fluence time (s and min) = (Fluence [J/cm2] * 1000 [mJ/J]) / E [mW/cm2]
        t_4j_min = ((self.fluence_lo * 1000.0) / mean_e) / 60.0 if mean_e > 0 else float("inf")
        t_10j_min = ((self.fluence_hi * 1000.0) / mean_e) / 60.0 if mean_e > 0 else float("inf")

        return {
            "mean_irradiance_mw_cm2": mean_e,
            "max_irradiance_mw_cm2": max_e,
            "min_irradiance_mw_cm2": min_e,
            "std_irradiance_mw_cm2": std_e,
            "cv_pct": cv_pct,
            "uniformity_min_max": u_ratio,
            "time_for_4j_cm2_min": t_4j_min,
            "time_for_10j_cm2_min": t_10j_min,
        }

    def check_optical_energy_conservation(
        self,
        emitter_pos_mm: np.ndarray,
        phi_e_per_led_w: float,
        viewing_angle_deg: float,
        z_mm: float = 50.0,
    ) -> Dict[str, float]:
        """
        Verify total radiant flux conservation over a wide plane (e.g. 2000x2000 mm at z=50 mm):
        Integral of E(x, y, z) dx dy -> sum(Phi_e_i) as integration domain -> infinity.
        Analytically for m=1 at span 2000 mm (+/-1000 mm) and z=50 mm, fraction captured > 99.5%.
        """
        span_mm = 2000.0
        n = 401
        TX, TY, e_mw_cm2 = self.irradiance_map(
            emitter_pos_mm, phi_e_per_led_w, viewing_angle_deg, z_mm, plane_span_mm=span_mm, grid_n=n
        )
        dx_cm = (span_mm / (n - 1)) * 0.1
        dy_cm = dx_cm
        total_captured_w = float(np.sum(e_mw_cm2) * 1e-3 * dx_cm * dy_cm)
        total_emitted_w = len(emitter_pos_mm) * phi_e_per_led_w
        return {
            "total_emitted_w": total_emitted_w,
            "integrated_wide_plane_w": total_captured_w,
            "capture_ratio": total_captured_w / total_emitted_w if total_emitted_w > 0 else 0.0,
        }

    def grid_convergence_study(
        self, phi_red_w: float, phi_nir_w: float, z_mm: float = 50.0
    ) -> List[Dict[str, Any]]:
        """Check numerical convergence across N = [41, 81, 121, 241]."""
        pos = self.generate_led_positions("checkerboard")
        ang_r = val(self.leds["red_660"], "viewing_angle_deg")
        ang_n = val(self.leds["nir_850"], "viewing_angle_deg")
        results = []
        for n in [41, 81, 121, 241]:
            TX, TY, er = self.irradiance_map(pos["red_18"], phi_red_w, ang_r, z_mm, grid_n=n)
            _, _, en = self.irradiance_map(pos["nir_18"], phi_nir_w, ang_n, z_mm, grid_n=n)
            st = self.mask_statistics(TX, TY, er + en)
            st["grid_n"] = n
            st["dx_mm"] = 60.0 / (n - 1)
            results.append(st)
        return results

    def evaluate_configuration(
        self,
        positions: Dict[str, np.ndarray],
        phi_red_w: float,
        phi_nir_w: float,
        phi_blue_w: float,
        z_mm: float,
        mask_size_mm: float = None,
        plane_span_mm: float = None,
        grid_n: int = None,
        ang_red_deg: float = None,
        ang_nir_deg: float = None,
        ang_blue_deg: float = None,
    ) -> Dict[str, Any]:
        """
        Evaluate full finite-array Lambertian superposition across 660 nm, 850 nm,
        combined Mode 1, and 451 nm Blue at arbitrary working distance (20-150 mm)
        and target mask size. Returns separate wavelength maps and statistics.
        """
        m_size = mask_size_mm or self.mask_size_mm
        span = plane_span_mm or max(60.0, m_size + 20.0)
        ang_r = ang_red_deg if ang_red_deg is not None else val(self.leds["red_660"], "viewing_angle_deg")
        ang_n = ang_nir_deg if ang_nir_deg is not None else val(self.leds["nir_850"], "viewing_angle_deg")
        ang_b = ang_blue_deg if ang_blue_deg is not None else val(self.leds["blue_450"], "viewing_angle_deg")

        TX, TY, e_red = self.irradiance_map(positions["red_18"], phi_red_w, ang_r, z_mm, span, grid_n)
        _, _, e_nir = self.irradiance_map(positions["nir_18"], phi_nir_w, ang_n, z_mm, span, grid_n)
        _, _, e_blue = self.irradiance_map(positions["all_36"], phi_blue_w, ang_b, z_mm, span, grid_n)
        e_mode1 = e_red + e_nir

        return {
            "z_mm": float(z_mm),
            "mask_size_mm": float(m_size),
            "TX": TX,
            "TY": TY,
            "e_red": e_red,
            "e_nir": e_nir,
            "e_mode1": e_mode1,
            "e_blue": e_blue,
            "stats_red": self.mask_statistics(TX, TY, e_red, m_size),
            "stats_nir": self.mask_statistics(TX, TY, e_nir, m_size),
            "stats_mode1": self.mask_statistics(TX, TY, e_mode1, m_size),
            "stats_blue": self.mask_statistics(TX, TY, e_blue, m_size),
        }
