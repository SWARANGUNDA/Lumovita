"""Automated verification tests for Phase 3 Solar Scheduling, Integrated Opt & Virtual Lab."""

import json
import sys
from pathlib import Path
import pandas as pd
from PIL import Image

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.adaptive_solar import AdaptiveSolarScheduler


def test_adaptive_solar_conservation_and_reserve_enforcement():
    """Adaptive solar scheduler must conserve hourly energy and keep SoC strictly >= 20%."""
    params = load_parameters()
    sched = AdaptiveSolarScheduler(params)
    df_yr = sched.solar.load_nasa_power_hourly()

    _, sm_fix = sched.simulate_schedule(df_yr, "fixed", target_sessions_per_day=16, initial_soc=0.60)
    _, sm_adp = sched.simulate_schedule(df_yr, "adaptive", target_sessions_per_day=16, initial_soc=0.60)

    assert sm_fix["max_step_residual_wh"] < 1e-9
    assert abs(sm_fix["global_conservation_residual_wh"]) < 1e-8
    assert sm_adp["max_step_residual_wh"] < 1e-9
    assert abs(sm_adp["global_conservation_residual_wh"]) < 1e-8

    # Adaptive avoids both brownout energy deficits and afternoon thermal aborts
    assert sm_adp["infeasible_energy_exposures"] == 0
    assert sm_adp["infeasible_thermal_exposures"] == 0
    assert sm_adp["min_soc_pct"] >= 20.0
    assert sm_adp["completed_exposures"] > sm_fix["completed_exposures"]


def test_final_figures_and_virtual_lab_parity():
    """Verify Phase 3 figures (fig25..27), CSV summaries, and embedded HTML virtual lab parity."""
    for fname in [
        "fig25_adaptive_solar_scheduling.png",
        "fig26_integrated_multiobjective_comparison.png",
        "fig27_consolidated_uncertainty.png",
    ]:
        fpath = V3_ROOT / "results" / "figures" / fname
        assert fpath.exists() and fpath.stat().st_size > 25_000
        with Image.open(fpath) as img:
            assert img.width >= 1800

    df_sol = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_SOLAR_SCHEDULING_COMPARISON.csv")
    df_int = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_INTEGRATED_OPTIMIZATION.csv")
    df_unc = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_FINAL_UNCERTAINTY_SUMMARY.csv")
    assert len(df_sol) == 10
    assert len(df_int) == 10
    assert len(df_unc) == 10

    vlab_path = V3_ROOT / "virtual_lab" / "lumovita_virtual_lab.html"
    assert vlab_path.exists()
    html_text = vlab_path.read_text(encoding="utf-8")
    assert "__EMBEDDED_JSON__" not in html_text
    assert '"r_sense_ohm": {"value": 0.57' in html_text
    assert "4_Integrated_Opt_Th_Energy" in html_text
