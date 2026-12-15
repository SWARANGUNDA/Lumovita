"""Automated battery SoC bounds, solar energy conservation, and figure-dataset parity tests."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.battery import BatteryPackModel
from models.solar import SolarAutonomyModel


def test_battery_specs_and_soc_bounds():
    params = load_parameters()
    bat = BatteryPackModel(params)
    assert np.isclose(bat.e_nom_wh, 18.00, atol=1e-9)
    assert np.isclose(bat.e_usable_wh, 14.40, atol=1e-9)
    assert 3.00 <= bat.v_cutoff_system <= 4.20


def test_nasa_power_solar_energy_conservation_and_bounds():
    params = load_parameters()
    bat = BatteryPackModel(params)
    solar = SolarAutonomyModel(params, bat)
    df_hourly = solar.load_nasa_power_hourly()
    assert len(df_hourly) == 8784

    trace_df, summary = solar.simulate_energy_trace(df_hourly, e_session_wh=0.65, sessions_per_day=10.0, initial_soc=0.50)

    # Strict step-by-step and global energy conservation
    assert summary["max_step_residual_wh"] < 1e-12
    assert abs(summary["global_conservation_residual_wh"]) < 1e-9

    # Strict SoC bounds [0.20, 1.00]
    assert summary["min_soc"] >= 0.20 - 1e-12
    assert summary["max_soc"] <= 1.00 + 1e-12
    assert summary["total_curtailed_wh"] > 0.0  # Full battery must curtail excess solar


def test_exported_datasets_and_figures_exist_and_match():
    """Verify baseline execution produced all expected CSVs, figures, and deterministic summaries."""
    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"

    expected_figs = [
        "fig1_electrical_operating_envelope.png",
        "fig2_optical_dosimetry_baseline.png",
        "fig3_thermal_transient_safety.png",
        "fig4_solar_autonomy_nasa_power.png",
    ]
    for fn in expected_figs:
        p = fig_dir / fn
        assert p.exists() and p.stat().st_size > 10000

    df_base = pd.read_csv(rep_dir / "LUMOVITA_BASELINE_RESULTS.csv")
    df_elec = pd.read_csv(csv_dir / "electrical_operating_envelope.csv")
    df_opt = pd.read_csv(csv_dir / "optical_channel_summary.csv")
    df_therm = pd.read_csv(csv_dir / "thermal_steady_state_summary.csv")
    df_sol = pd.read_csv(csv_dir / "solar_autonomy_scenarios.csv")

    # Cross-check key metrics between master baseline summary CSV and domain CSVs
    m1_opt_mean = df_opt.loc[df_opt["case"] == "Design A Mode 1 (Red+NIR, Checkerboard)", "mean_irradiance_mw_cm2"].values[0]
    base_opt_mean = df_base.loc[df_base["metric"] == "Design A Mode 1 Red+NIR Irradiance (Checkerboard)", "value"].values[0]
    assert np.isclose(m1_opt_mean, base_opt_mean, rtol=1e-9)

    therm_act25 = df_therm.loc[df_therm["scenario"] == "Design A Mode 1 Active @ 25C", "t_hs_ss_c"].values[0]
    base_therm25 = df_base.loc[df_base["metric"] == "Thermal T_hs Active Steady-State @ 25C", "value"].values[0]
    assert np.isclose(therm_act25, base_therm25, rtol=1e-9)

    sol_year_mean = df_sol.loc[df_sol["scenario"] == "Full Year 2024 (366 days)", "mean_daily_harvest_wh"].values[0]
    base_sol_mean = df_base.loc[df_base["metric"] == "Solar Harvest Full-Year 2024 Mean", "value"].values[0]
    assert np.isclose(sol_year_mean, base_sol_mean, rtol=1e-9)

    # Check operating envelope has all 49 points 3.00 .. 4.20V
    assert len(df_elec) == 49
    assert np.isclose(df_elec["v_batt_v"].min(), 3.00)
    assert np.isclose(df_elec["v_batt_v"].max(), 4.20)
