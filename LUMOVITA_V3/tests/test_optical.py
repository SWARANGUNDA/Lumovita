"""Automated optical conservation, symmetry, convergence, and unit consistency tests."""

import sys
from pathlib import Path
import numpy as np

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val
from models.electrical import ElectricalModel
from models.optical import OpticalModel


def test_optical_energy_conservation_and_wpe():
    params = load_parameters()
    elec = ElectricalModel(params)
    opt = OpticalModel(params)

    m1 = elec.analyze_design_a_mode1()
    m2 = elec.analyze_design_a_mode2_blue()

    # Radiant power must strictly be less than electrical input power (WPE < 1)
    assert 0.0 < m1["wpe_red"] < 1.0
    assert 0.0 < m1["wpe_nir"] < 1.0
    assert 0.0 < m2["wpe_blue"] < 1.0
    assert m1["phi_total_w"] < m1["p_led_total_w"]
    assert m2["phi_total_w"] < m2["p_led_total_w"]

    # Hemispheric wide-plane integral must capture >99% of emitted radiant flux (unit conversion check)
    pos = opt.generate_led_positions("checkerboard")
    ang_r = val(params["leds"]["red_660"], "viewing_angle_deg")
    cons = opt.check_optical_energy_conservation(pos["red_18"], m1["phi_red_1_w"], ang_r, z_mm=50.0)
    assert 0.99 < cons["capture_ratio"] <= 1.005


def test_checkerboard_symmetry_and_grid_convergence():
    params = load_parameters()
    elec = ElectricalModel(params)
    opt = OpticalModel(params)
    m1 = elec.analyze_design_a_mode1()

    pos_chk = opt.generate_led_positions("checkerboard")
    pos_str = opt.generate_led_positions("striped")

    # Checkerboard must have centered centroids (0, 0); striped had +/-4 mm X skew
    assert abs(np.mean(pos_chk["red_18"][:, 0])) < 1e-12
    assert abs(np.mean(pos_chk["nir_18"][:, 0])) < 1e-12
    assert abs(np.mean(pos_str["red_18"][:, 0]) + 4.0) < 1e-12
    assert abs(np.mean(pos_str["nir_18"][:, 0]) - 4.0) < 1e-12

    # Grid convergence between N=121 and N=241 must be < 0.2%
    conv = opt.grid_convergence_study(m1["phi_red_1_w"], m1["phi_nir_1_w"], z_mm=50.0)
    e_121 = conv[2]["mean_irradiance_mw_cm2"]
    e_241 = conv[3]["mean_irradiance_mw_cm2"]
    rel_diff = abs(e_121 - e_241) / e_241
    assert rel_diff < 0.002


def test_analytical_on_axis_single_led_check():
    """Compare numerical single-LED irradiance at (0,0,z) with analytical E = Phi_e/(pi * z^2) * 0.1."""
    params = load_parameters()
    opt = OpticalModel(params)
    phi = 0.025  # 25 mW
    z_mm = 50.0
    TX, TY, e_map = opt.irradiance_map(np.array([[0.0, 0.0]]), phi, 120.0, z_mm, grid_n=121)
    mid = 121 // 2
    e_num = e_map[mid, mid]
    e_exact = (phi / (np.pi * (0.050 ** 2))) * 0.1
    assert np.isclose(e_num, e_exact, rtol=1e-10)
