"""Automated tests for Phase 3 MultiphysicsOptimizer (Configurations A-E)."""

import sys
from pathlib import Path
import pandas as pd

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.multiphysics_optimizer import MultiphysicsOptimizer


def test_weighted_geometry_sweep_and_reproducibility():
    """Normalized weighted-sum geometry solver must respect bounds and remain deterministic."""
    params = load_parameters()
    mo = MultiphysicsOptimizer(params)
    df1 = mo.solve_weighted_geometry_sweep([(0.50, 0.35, 0.15)])
    df2 = mo.solve_weighted_geometry_sweep([(0.50, 0.35, 0.15)])

    assert abs(df1.iloc[0]["pitch_mm"] - df2.iloc[0]["pitch_mm"]) < 1e-6
    assert 4.5 <= df1.iloc[0]["pitch_mm"] <= 16.0
    assert 20.0 <= df1.iloc[0]["working_distance_mm"] <= 150.0


def test_five_configurations_a_to_e_comparison():
    """Config E must achieve strictly < 0.5% fluence error, <= 41 C heatsink, and zero annual brownouts."""
    df_final = pd.read_csv(V3_ROOT / "reports" / "LUMOVITA_FINAL_COMPARISON.csv")
    assert len(df_final) == 5
    cfg_e = df_final[df_final["config_id"] == "E_Integrated_Opt_Th_Energy"].iloc[0]
    cfg_c = df_final[df_final["config_id"] == "C_Adaptive_Optical"].iloc[0]
    assert cfg_e["abs_fluence_error_pct"] < 0.5
    assert cfg_e["max_t_hs_c"] <= 41.0
    assert cfg_e["session_energy_wh"] < cfg_c["session_energy_wh"]
    assert cfg_e["annual_infeasible_16d"] == 0
