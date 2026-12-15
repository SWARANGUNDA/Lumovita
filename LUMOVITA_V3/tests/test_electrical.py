"""Automated electrical verification tests for LUMOVITA V3.0."""

import sys
from pathlib import Path
import numpy as np

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.battery import BatteryPackModel
from models.electrical import ElectricalModel


def test_design_a_power_conservation_and_limits():
    params = load_parameters()
    elec = ElectricalModel(params)
    m1 = elec.analyze_design_a_mode1()
    m2 = elec.analyze_design_a_mode2_blue()

    # Exact KVL: P_led + P_ballast == V_rail * I_total
    assert abs(m1["kvl_residual_w"]) < 1e-12
    assert abs(m2["kvl_residual_w"]) < 1e-12

    # Boost driver power balance: P_in == P_out + P_loss at every voltage
    for pt in list(m1["operating_points"].values()) + list(m2["operating_points"].values()):
        assert abs(pt["p_in_w"] - (pt["p_out_total_w"] + pt["p_driver_loss_w"])) < 1e-12
        assert 0.0 < pt["efficiency"] < 1.0
        # Must remain within typical TPS61165 switch current limit and OVP across 3.0-4.2V
        assert pt["within_typ_ilim"], f"Exceeded typical ILIM at {pt['v_in_v']}V"
        assert pt["within_v_ovp"], f"Exceeded OVP at {pt['v_in_v']}V"

    # Fan 5V boost compatibility
    assert elec.p_fan_batt > elec.p_fan_mech
    assert abs(elec.p_fan_batt - (elec.p_fan_mech / elec.eta_fan_boost)) < 1e-12


def test_design_b_infeasible_reference_flags():
    params = load_parameters()
    elec = ElectricalModel(params)
    bat = BatteryPackModel(params)
    b = elec.analyze_design_b_infeasible_reference()

    # Design B must be flagged infeasible on TPS61165 and on 5A PCM
    assert not b["feasible_tps61165_red"]
    assert not b["feasible_tps61165_nir"]
    assert not b["feasible_5a_pcm"]
    assert b["i_batt_nom_a"] > bat.i_ocp_typ_a


def test_electrical_reproducibility():
    params = load_parameters()
    e1 = ElectricalModel(params).analyze_design_a_mode1()
    e2 = ElectricalModel(params).analyze_design_a_mode1()
    assert np.isclose(e1["p_sys_total_nom_w"], e2["p_sys_total_nom_w"], atol=1e-12)
