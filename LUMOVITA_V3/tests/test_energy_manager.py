"""Automated scientific tests for Phase 2C 3-Strategy EnergyManager."""

import sys
from pathlib import Path
import pandas as pd

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.energy_manager import EnergyManager


def test_energy_manager_3_strategies_and_conservation():
    """All 3 strategies must conserve step & global energy and preserve reserve in adaptive modes."""
    params = load_parameters()
    em = EnergyManager(params)
    df_yr = em.solar.load_nasa_power_hourly()

    results = {}
    for strat in em.STRATEGIES:
        _, sm = em.simulate(df_yr, strategy=strat, target_sessions_per_day=16, capacity_scale=0.80)
        assert sm["max_step_residual_wh"] < 1e-9
        assert abs(sm["global_conservation_residual_wh"]) < 1e-8
        results[strat] = sm

    assert results["adaptive_solar"]["min_soc_pct"] >= 20.0
    assert results["adaptive_solar"]["infeasible_thermal_exposures"] == 0
    assert results["adaptive_solar"]["completed_exposures"] >= results["battery_aware"]["completed_exposures"]
    assert results["adaptive_solar"]["total_electrical_consumed_wh"] < results["fixed"]["total_electrical_consumed_wh"]


def test_phase2c_outputs_exist():
    """Check Phase 2C comparison CSV and plots."""
    df = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_ENERGY_COMPARISON.csv")
    assert len(df) == 24  # 8 scenarios x 3 strategies
    for fn in ["fig28_energy_management_soc.png", "fig29_energy_scheduling_comparison.png"]:
        p = V3_ROOT / "results" / "figures" / fn
        assert p.exists() and p.stat().st_size > 20_000
