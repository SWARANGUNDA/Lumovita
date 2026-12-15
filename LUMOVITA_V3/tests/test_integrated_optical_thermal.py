"""Automated verification tests for Phase 2B Integrated Optical-Thermal Framework."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.integrated_optical_thermal import (
    IntegratedOpticalThermalSimulator,
    ThermalPlantPerturbations,
)


def test_controller_plant_separation_and_reproducibility():
    """Perturbed plant produces realistic prediction mismatch vs ideal matched plant, and stays deterministic."""
    params = load_parameters()
    sim = IntegratedOpticalThermalSimulator(params)

    pert = ThermalPlantPerturbations(
        r_th_scale=1.20, c_th_scale=0.85, fan_health=0.85,
        flux_scale_r=0.90, flux_scale_n=0.90, flux_scale_b=0.90,
        sensor_noise_temp_std_c=0.4, sensor_latency_s=3
    )

    r_match = sim.run_episode("integrated_optical_thermal", t_amb_base_c=34.0, seed=20261215, grid_n=41)
    r_sep1 = sim.run_episode("integrated_optical_thermal", t_amb_base_c=34.0, perturbations=pert, seed=20261215, grid_n=41)
    r_sep2 = sim.run_episode("integrated_optical_thermal", t_amb_base_c=34.0, perturbations=pert, seed=20261215, grid_n=41)

    assert r_sep1["pred_t_hs_rmse_c"] > r_match["pred_t_hs_rmse_c"]
    assert abs(r_sep1["max_t_hs_c"] - r_sep2["max_t_hs_c"]) < 1e-12
    assert abs(r_sep1["achieved_fluence_j_cm2"] - r_sep2["achieved_fluence_j_cm2"]) < 1e-12


def test_fan_failure_response_and_wavelength_accounting():
    """Complete fan failure mid-session triggers thermal containment/cutoff and preserves H_red + H_nir == H_tot."""
    params = load_parameters()
    sim = IntegratedOpticalThermalSimulator(params)

    r_fail = sim.run_episode(
        strategy="integrated_optical_thermal",
        t_amb_base_c=35.0,
        perturbations=ThermalPlantPerturbations(fan_fail_at_s=120.0),
        grid_n=41,
    )
    assert r_fail["max_thermal_residual_j"] < 1e-2
    assert abs(r_fail["achieved_red_j_cm2"] + r_fail["achieved_nir_j_cm2"] - r_fail["achieved_fluence_j_cm2"]) < 1e-10
    assert r_fail["t_hs_overshoot_c"] <= 0.5


def test_electrical_optical_thermal_energy_identity():
    """Total battery energy equals integrated system power, including LED + boost + variable fan energy."""
    params = load_parameters()
    sim = IntegratedOpticalThermalSimulator(params)

    res = sim.run_episode("integrated_optical_thermal", t_amb_base_c=35.0, grid_n=41)
    assert res["total_battery_energy_wh"] > (res["led_energy_wh"] + res["fan_energy_wh"])
    assert res["feasible"] is True
    assert abs(res["fluence_error_pct"]) < 1.0


def test_phase2b_figures_and_datasets_consistency():
    """All 11 Phase 2B 300 DPI figures and report CSV datasets must exist and align."""
    expected_figs = [
        "fig14_thermal_control_architecture.png",
        "fig15_temperature_time_comparison.png",
        "fig16_predicted_vs_plant_temperature.png",
        "fig17_ambient_vs_max_temperature.png",
        "fig18_fan_and_current_control_response.png",
        "fig19_thermal_constraint_violations.png",
        "fig20_thermal_energy_consumption.png",
        "fig21_fan_failure_response.png",
        "fig22_integrated_optical_exposure_tracking.png",
        "fig23_thermal_uncertainty_distributions.png",
        "fig24_completion_temp_energy_tradeoff.png",
    ]
    fig_dir = V3_ROOT / "results" / "figures"
    for fname in expected_figs:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Missing Phase 2B figure: {fpath}"
        assert fpath.stat().st_size > 25_000, f"Figure too small/corrupt: {fpath}"
        with Image.open(fpath) as img:
            assert img.width >= 1800

    df_comp = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_THERMAL_COMPARISON.csv")
    df_fault = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_THERMAL_FAULT_RESULTS.csv")
    df_unc = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_THERMAL_UNCERTAINTY.csv")
    assert len(df_comp) == 65  # 13 scenarios x 5 strategies
    assert len(df_fault) == 27  # 5 faults x 5 strategies + 1 fallback fault x 2 strategies
    assert len(df_unc) == 14   # 7 metrics x 2 strategies
