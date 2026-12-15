"""Automated 3-node thermal energy-balance, transient ODE verification, and fault tests."""

import sys
from pathlib import Path
import numpy as np

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.electrical import ElectricalModel
from models.thermal import ThermalModel


def test_thermal_energy_balance_and_ode_convergence():
    params = load_parameters()
    elec = ElectricalModel(params)
    therm = ThermalModel(params)
    m1 = elec.analyze_design_a_mode1()

    p_led = m1["p_th_leds_w"]
    p_encl = m1["p_bal_total_w"] + m1["p_sense_w"] + m1["p_drv_loss_nom_w"] + elec.p_fan_boost_loss

    for active in [True, False]:
        for tamb in [25.0, 40.0]:
            ss = therm.steady_state_analytical(p_led, p_encl, tamb, active_cooling=active)
            # Exact energy balance: Q_out_ambient == P_th_led + P_encl
            assert abs(ss["energy_balance_residual_w"]) < 1e-12
            # Physical ordering: T_j >= T_hs >= T_amb
            assert ss["t_j_ss_c"] >= ss["t_hs_ss_c"] >= tamb

    # Compare long-time ODE integration (7200 s) with analytical steady state
    ss_act = therm.steady_state_analytical(p_led, p_encl, 25.0, active_cooling=True)
    tr = therm.simulate_transient(p_led, p_encl, 25.0, duration_s=7200.0, active_cooling=True)
    assert abs(tr["t_hs_final_c"] - ss_act["t_hs_ss_c"]) < 0.01
    assert abs(tr["t_j_final_c"] - ss_act["t_j_ss_c"]) < 0.01
    assert abs(tr["t_air_final_c"] - ss_act["t_air_ss_c"]) < 0.01


def test_thermal_fan_failure_exceeds_limit_in_hot_ambient():
    params = load_parameters()
    elec = ElectricalModel(params)
    therm = ThermalModel(params)
    m1 = elec.analyze_design_a_mode1()

    p_led = m1["p_th_leds_w"]
    p_encl = m1["p_bal_total_w"] + m1["p_sense_w"] + m1["p_drv_loss_nom_w"] + elec.p_fan_boost_loss
    tr_fail = therm.simulate_transient(p_led, p_encl, 40.0, duration_s=3600.0, active_cooling=True, fan_fail_at_s=900.0)
    # Must show surface temperature rises above 41 C under 40 C hot ambient + fan stall
    assert tr_fail["t_hs_final_c"] > 41.0
