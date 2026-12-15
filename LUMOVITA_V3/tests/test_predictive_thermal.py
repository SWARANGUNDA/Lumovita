"""Automated verification tests for Phase 2B Dynamic & Predictive Thermal Controllers."""

import sys
from pathlib import Path
import numpy as np

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.thermal import ThermalModel
from models.electrical import ElectricalModel
from models.predictive_thermal import PredictiveThermalController
from models.integrated_optical_thermal import (
    IntegratedOpticalThermalSimulator,
    ThermalPlantPerturbations,
)


def test_variable_thermal_energy_conservation_and_steady_state():
    """Variable-speed 3-node thermal network must conserve energy and match analytical steady state."""
    params = load_parameters()
    tm = ThermalModel(params)
    elec = ElectricalModel(params)

    for u_fan in [0.0, 0.5, 1.0]:
        p_fan_b, _, p_fan_l = tm.fan_electrical_power_w(u_fan)
        op = elec.evaluate_mode_at_operating_point(
            "mode1", elec.i_out_bulk, 3.60, t_j_c=40.0,
            fan_power_batt_w=p_fan_b, fan_power_loss_w=p_fan_l
        )
        # Analytical steady-state exact balance
        ss = tm.steady_state_variable_cooling(
            op["p_th_leds_w"], op["p_encl_w"], t_amb_c=25.0, fan_speed_frac=u_fan
        )
        assert abs(ss["energy_balance_residual_w"]) < 1e-12

        # Step transient to steady state (~9 passive time constants = 3600 s) and verify convergence
        tj, ths, tair = 25.0, 25.0, 25.0
        for _ in range(1800):
            sr = tm.step_rk4_variable(
                tj, ths, tair, op["p_th_leds_w"], op["p_encl_w"], 25.0,
                dt_s=2.0, fan_speed_frac=u_fan
            )
            assert abs(sr["energy_residual_j"]) < 1e-3
            tj, ths, tair = sr["t_j_c"], sr["t_hs_c"], sr["t_air_c"]

        assert abs(tj - ss["t_j_ss_c"]) < 0.05
        assert abs(ths - ss["t_hs_ss_c"]) < 0.05
        assert abs(tair - ss["t_air_ss_c"]) < 0.05


def test_numerical_timestep_convergence():
    """Sub-stepped RK4 step integration converges cleanly between dt=2.0 s, 1.0 s, and 0.5 s."""
    params = load_parameters()
    tm = ThermalModel(params)
    states = {}
    for dt in [2.0, 1.0, 0.5]:
        n_steps = int(round(120.0 / dt))
        tj, ths, tair = 25.0, 25.0, 25.0
        for _ in range(n_steps):
            sr = tm.step_rk4_variable(tj, ths, tair, 1.8, 1.2, 25.0, dt_s=dt, fan_speed_frac=0.6)
            tj, ths, tair = sr["t_j_c"], sr["t_hs_c"], sr["t_air_c"]
        states[dt] = (tj, ths, tair)

    assert abs(states[2.0][1] - states[0.5][1]) < 0.01
    assert abs(states[1.0][1] - states[0.5][1]) < 0.002


def test_nominal_prediction_accuracy_and_optimizer_fallback():
    """Nominal plant yields sub-0.05 C 1-step prediction RMSE; forced optimizer failure engages fallback."""
    params = load_parameters()
    sim = IntegratedOpticalThermalSimulator(params)

    # Ideal matched run -> 1-step prediction error strictly < 0.05 C
    r_nom = sim.run_episode(
        strategy="integrated_optical_thermal",
        t_amb_base_c=35.0,
        perturbations=ThermalPlantPerturbations(),
        grid_n=41,
    )
    assert r_nom["pred_t_hs_rmse_c"] < 0.05
    assert r_nom["t_hs_overshoot_c"] <= 0.10

    # Forced optimizer failure -> deterministic fallback shield engages cleanly
    r_fb = sim.run_episode(
        strategy="predictive_thermal",
        t_amb_base_c=35.0,
        force_optimizer_failure=True,
        grid_n=41,
    )
    assert r_fb["fallback_count"] > 0
    assert r_fb["t_hs_overshoot_c"] <= 0.25


def test_infeasible_45c_ambient_detection():
    """Ambient temperature > 41.0 C limit must immediately trigger safe thermal cutoff."""
    params = load_parameters()
    sim = IntegratedOpticalThermalSimulator(params)

    for strat in sim.STRATEGIES:
        r = sim.run_episode(strategy=strat, t_amb_base_c=45.0, grid_n=41)
        assert r["feasible"] is False
        assert r["termination_reason"] == "INFEASIBLE_THERMAL_LIMIT"
