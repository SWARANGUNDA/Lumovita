"""Automated verification tests for Phase 2A Optical Array Optimizer & Sweeps."""

import sys
from pathlib import Path
import json
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.config_loader import load_parameters, V3_ROOT, val
from models.optical_optimizer import OpticalArrayOptimizer


def test_5_arrangement_equivalence_and_wavelength_conservation():
    """All 5 arrangements must share identical 36 LEDs, electrical input, and energy-conserving optical fields."""
    params = load_parameters()
    opt_eng = OpticalArrayOptimizer(params)
    pitch = val(params["optical_geometry"], "pitch_mm")
    z = val(params["optical_geometry"], "working_distance_mm")

    _, info = opt_eng.optimize_discrete_wavelength_placement(pitch_mm=pitch, z_mm=z, grid_n=41)

    for lname in ["striped", "checkerboard", "concentric", "symmetric_wavelength"]:
        pos = opt_eng.opt.generate_led_positions(lname, pitch_mm=pitch)
        assert pos["all_36"].shape == (36, 2)
        assert pos["red_18"].shape == (18, 2)
        assert pos["nir_18"].shape == (18, 2)

        ev = opt_eng.evaluate_mode1_and_mode2(pos, lname, pitch, z, grid_n=61)
        raw = ev["_eval_raw"]
        # Additive wavelength superposition on Mode 1 plane
        assert np.allclose(raw["e_mode1"], raw["e_red"] + raw["e_nir"], atol=1e-10)

    # Optimized discrete placement must beat striped & checkerboard in combined Mode 1 CV%
    ev_chk = opt_eng.evaluate_mode1_and_mode2(
        opt_eng.opt.generate_led_positions("checkerboard", pitch), "checkerboard", pitch, z, grid_n=81
    )
    ev_opt = opt_eng.evaluate_mode1_and_mode2(info["positions"], "optimized", pitch, z, grid_n=81)
    assert ev_opt["m1_cv_pct"] < ev_chk["m1_cv_pct"]


def test_analytical_far_field_limiting_case():
    """At z = 500 mm (z >> array span 40 mm), 36-LED array approaches 36x on-axis Lambertian point source."""
    params = load_parameters()
    opt_eng = OpticalArrayOptimizer(params)
    z_far_mm = 500.0
    pos = opt_eng.opt.generate_led_positions("checkerboard", pitch_mm=8.0)

    TX, TY, e_blue_far = opt_eng.opt.irradiance_map(
        pos["all_36"], opt_eng.op_m2["phi_blue_1_w"], 120.0, z_far_mm, plane_span_mm=20.0, grid_n=5
    )
    center_irrad = float(e_blue_far[2, 2])  # (0, 0) center point
    # Analytical center point-source approximation: N * Phi_e * (m+1) / (2 * pi * r_cm^2)
    z_cm = z_far_mm * 0.1
    m = 1.0
    point_approx = 36.0 * opt_eng.op_m2["phi_blue_1_w"] * ((m + 1.0) / (2.0 * np.pi * (z_cm ** 2))) * 1000.0
    rel_diff = abs(center_irrad - point_approx) / point_approx
    # Off-axis positions at +/- 20 mm add ~0.2% cosine roll-off at z=500 mm
    assert rel_diff < 0.005


def test_optimization_reproducibility():
    """Repeated seeded discrete optimization + SciPy L-BFGS-B must return bit-for-bit identical outcomes."""
    params = load_parameters()
    opt_eng = OpticalArrayOptimizer(params)

    m1, info1 = opt_eng.optimize_discrete_wavelength_placement(pitch_mm=8.0, z_mm=50.0, grid_n=41, seed=20261215)
    m2, info2 = opt_eng.optimize_discrete_wavelength_placement(pitch_mm=8.0, z_mm=50.0, grid_n=41, seed=20261215)
    assert np.array_equal(m1, m2)
    assert info1["red_indices"] == info2["red_indices"]

    p1 = opt_eng.optimize_continuous_geometry(m1, weight_uniformity=0.5, grid_n=25)
    p2 = opt_eng.optimize_continuous_geometry(m1, weight_uniformity=0.5, grid_n=25)
    assert abs(p1["pitch_mm"] - p2["pitch_mm"]) < 1e-6
    assert abs(p1["working_distance_mm"] - p2["working_distance_mm"]) < 1e-6


def test_phase2a_figures_and_datasets_consistency():
    """All 9 Phase 2A PNG figures (>= 300 DPI) and corresponding CSV datasets must exist and align."""
    expected_figs = [
        "fig5_wavelength_irradiance_maps.png",
        "fig6_irradiance_vs_distance.png",
        "fig7_led_arrangement_comparison.png",
        "fig8_uniformity_vs_spacing.png",
        "fig9_fixed_vs_adaptive_comparison.png",
        "fig10_time_varying_distance_fluence_tracking.png",
        "fig11_energy_consumption_comparison.png",
        "fig12_optimization_tradeoff_pareto.png",
        "fig13_monte_carlo_uncertainty.png",
    ]
    fig_dir = V3_ROOT / "results" / "figures"
    for fname in expected_figs:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Missing Phase 2A figure: {fpath}"
        assert fpath.stat().st_size > 25_000, f"Figure too small/corrupt: {fpath}"
        with Image.open(fpath) as img:
            assert img.width >= 1800  # High-res 300 DPI raster export

    # Cross-check exported optimization & uncertainty CSVs against summaries
    df_opt = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_OPTIMIZATION_RESULTS.csv")
    df_comp = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_OPTICAL_COMPARISON.csv")
    df_mc = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_UNCERTAINTY_RESULTS.csv")
    assert len(df_opt) == 12  # 5 nominal arrangements + 7 Pareto weights
    assert len(df_comp) == 20  # 10 scenarios x 2 controllers
    assert len(df_mc) == 7    # 7 summary metrics

    with open(V3_ROOT / "results" / "summaries" / "phase2a_optimization_summary.json", "r", encoding="utf-8") as f:
        s_opt = json.load(f)
    chk_csv = df_opt[(df_opt["study"] == "5_arrangement_nominal_50mm_8mm") & (df_opt["arrangement"] == "checkerboard")].iloc[0]
    chk_json = [r for r in s_opt["arrangements_50mm"] if r["arrangement"] == "checkerboard"][0]
    assert abs(chk_csv["m1_cv_pct"] - chk_json["m1_cv_pct"]) < 1e-9
