"""Automated verification tests for Phase 2A Adaptive Optical Dosimetry Controller."""

import sys
from pathlib import Path
import numpy as np

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.adaptive_dosimetry import AdaptiveDosimetrySimulator, generate_distance_profile


def test_trapezoidal_fluence_integration_and_wavelength_accounting():
    """Constant distance simulation must satisfy H_red + H_nir == H_mode1 and match rectangular limit."""
    params = load_parameters()
    sim = AdaptiveDosimetrySimulator(params)

    res_m1 = sim.run_episode(
        controller_type="adaptive",
        mode="mode1",
        profile_name="constant",
        target_fluence_j_cm2=4.0,
        grid_n=81,
    )
    assert res_m1["feasible"] is True
    assert res_m1["termination_reason"] == "TARGET_FLUENCE_REACHED"
    assert abs(res_m1["abs_fluence_error_pct"]) < 0.5
    # Independent wavelength accounting identity
    sum_m1 = res_m1["achieved_red_j_cm2"] + res_m1["achieved_nir_j_cm2"]
    assert abs(sum_m1 - res_m1["achieved_fluence_j_cm2"]) < 1e-10
    assert res_m1["achieved_blue_j_cm2"] == 0.0

    # Independent Mode 2 Blue accounting
    res_m2 = sim.run_episode(
        controller_type="adaptive",
        mode="mode2_blue",
        profile_name="constant",
        target_fluence_j_cm2=4.0,
        grid_n=81,
    )
    assert res_m2["feasible"] is True
    assert abs(res_m2["achieved_blue_j_cm2"] - res_m2["achieved_fluence_j_cm2"]) < 1e-10
    assert res_m2["achieved_red_j_cm2"] == 0.0
    assert res_m2["achieved_nir_j_cm2"] == 0.0


def test_tps61165_ilim_and_thermal_constraint_enforcement():
    """Adaptive controller must strictly obey I_peak <= 0.96 A even at low SoC/V_batt < 3.28 V."""
    params = load_parameters()
    sim = AdaptiveDosimetrySimulator(params)

    res_low_fix = sim.run_episode(
        controller_type="fixed",
        mode="mode1",
        profile_name="constant",
        initial_soc=0.12,
        soc_floor=0.06,
        target_fluence_j_cm2=4.0,
        grid_n=41,
    )
    res_low_adp = sim.run_episode(
        controller_type="adaptive",
        mode="mode1",
        profile_name="constant",
        initial_soc=0.12,
        soc_floor=0.06,
        target_fluence_j_cm2=4.0,
        grid_n=41,
    )
    assert res_low_adp["feasible"] is True
    # Fixed controller does not derate at V_batt < 3.28 V -> violates 0.96 A I_LIM
    assert res_low_fix["ilim_violations"] > 0
    # Adaptive controller proactively caps current so zero I_LIM violations occur
    assert res_low_adp["ilim_violations"] == 0
    assert res_low_adp["max_i_peak_a"] <= 0.9601


def test_infeasible_target_detection():
    """Unattainable fluence before timeout and fan-fault overheating must be detected cleanly."""
    params = load_parameters()
    sim = AdaptiveDosimetrySimulator(params)

    # 1. Timeout infeasibility at z=150 mm with 15 J/cm^2 target
    res_timeout = sim.run_episode(
        controller_type="adaptive",
        mode="mode1",
        profile_name="constant_150",
        target_fluence_j_cm2=15.0,
        grid_n=41,
    )
    assert res_timeout["feasible"] is False
    assert res_timeout["termination_reason"] == "INFEASIBLE_TIMEOUT"

    # 2. Thermal cutoff infeasibility at 40 C ambient with passive fan fault
    res_therm = sim.run_episode(
        controller_type="adaptive",
        mode="mode1",
        profile_name="constant",
        target_fluence_j_cm2=4.0,
        t_amb_c=40.0,
        active_cooling=False,
        grid_n=41,
    )
    assert res_therm["feasible"] is False
    assert res_therm["termination_reason"] == "INFEASIBLE_THERMAL_LIMIT"


def test_adaptive_outperforms_fixed_under_distance_disturbance():
    """Adaptive controller cuts fluence tracking error under step/gradual distance changes."""
    params = load_parameters()
    sim = AdaptiveDosimetrySimulator(params)

    for prof in ["step_increase", "step_decrease", "gradual", "random"]:
        r_fix = sim.run_episode("fixed", mode="mode1", profile_name=prof, grid_n=61, seed=20261215)
        r_adp = sim.run_episode("adaptive", mode="mode1", profile_name=prof, grid_n=61, seed=20261215)
        assert r_adp["abs_fluence_error_pct"] < 0.5
        assert r_adp["abs_fluence_error_pct"] < r_fix["abs_fluence_error_pct"]
        # Close-range step_decrease saves energy by dimming + terminating earlier
        if prof == "step_decrease":
            assert r_adp["energy_consumed_wh"] < r_fix["energy_consumed_wh"]


def test_distance_profile_bounds_and_determinism():
    """All generated distance profiles stay strictly inside [20, 150] mm and remain deterministic."""
    z1 = generate_distance_profile("random", 100, seed=20261215)
    z2 = generate_distance_profile("random", 100, seed=20261215)
    assert np.array_equal(z1, z2)
    assert np.all((z1 >= 20.0) & (z1 <= 150.0))
