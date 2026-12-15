"""LUMOVITA V3.0 Phase 2C: 3-Strategy Adaptive Solar & Battery Energy Management Runner.

Compares:
  1. fixed (conventional baseline schedule)
  2. battery_aware (reserve protection + thermal gate, no solar surplus acceleration)
  3. adaptive_solar (full causal solar-surplus + reserve + thermal coordination)

Across full-year 2024 Hyderabad NASA POWER weather, clear-sky, typical, overcast,
consecutive 5-day low-solar monsoon streak, 80% aged battery capacity, and +4 C heat stress.

Exports reports/LUMOVITA_ENERGY_COMPARISON.csv, reports/LUMOVITA_PHASE2C_REPORT.md,
annual/seasonal CSVs, and 300 DPI figures (fig28_energy_management_soc.png,
fig29_energy_scheduling_comparison.png).
"""

import json
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.energy_manager import EnergyManager


def main() -> None:
    t0 = time.perf_counter()
    params = load_parameters()
    em = EnergyManager(params)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"
    for d in [csv_dir, fig_dir, rep_dir, sum_dir]:
        d.mkdir(parents=True, exist_ok=True)

    df_yr = em.solar.load_nasa_power_hourly()
    rep_days = em.solar.select_representative_days(df_yr)
    ls_start, ls_end, df_low5 = em.find_worst_consecutive_low_solar_days(df_yr, window_days=5)

    scenarios = [
        ("Annual_2024_12perDay", df_yr, 12, 0.60, 1.0, 0.0, 1.0),
        ("Annual_2024_16perDay", df_yr, 16, 0.60, 1.0, 0.0, 1.0),
        (f"ClearPeak_{rep_days['clear_peak_day']}", df_yr[df_yr["date"] == rep_days["clear_peak_day"]], 12, 0.50, 1.0, 0.0, 1.0),
        (f"Typical_{rep_days['median_typical_day']}", df_yr[df_yr["date"] == rep_days["median_typical_day"]], 12, 0.50, 1.0, 0.0, 1.0),
        (f"OvercastP10_{rep_days['overcast_p10_day']}", df_yr[df_yr["date"] == rep_days["overcast_p10_day"]], 12, 0.50, 1.0, 0.0, 1.0),
        (f"Consec5LowSolar_{ls_start}_to_{ls_end}", df_low5, 16, 0.35, 1.0, 0.0, 1.0),
        ("AgedBatt80pct_Annual_16perDay", df_yr, 16, 0.60, 0.80, 0.0, 1.0),
        ("HotAmbientPlus4C_Annual_16perDay", df_yr, 16, 0.60, 1.0, 4.0, 1.0),
    ]

    all_rows = []
    consec_traces = {}
    annual16_traces = {}

    for sc_id, df_sub, n_day, init_s, cap_s, t_off, sol_s in scenarios:
        for strat in em.STRATEGIES:
            tr, sm = em.simulate(
                df_sub, strategy=strat, target_sessions_per_day=n_day,
                initial_soc=init_s, capacity_scale=cap_s, t_amb_offset_c=t_off, solar_scale=sol_s,
            )
            sm["scenario_id"] = sc_id
            all_rows.append(sm)
            if sc_id.startswith("Consec5LowSolar"):
                tr_c = tr.copy()
                tr_c["strategy"] = strat
                consec_traces[strat] = tr_c
            if sc_id == "Annual_2024_16perDay":
                tr_a = tr.copy()
                tr_a["strategy"] = strat
                annual16_traces[strat] = tr_a

    df_comp = pd.DataFrame(all_rows)
    df_comp.to_csv(rep_dir / "LUMOVITA_ENERGY_COMPARISON.csv", index=False)
    df_comp.to_csv(csv_dir / "phase2c_energy_comparison.csv", index=False)

    df_consec = pd.concat(list(consec_traces.values()), ignore_index=True)
    df_consec.to_csv(csv_dir / "phase2c_consec_low_solar_trace.csv", index=False)

    df_ann16 = pd.concat(list(annual16_traces.values()), ignore_index=True)
    df_ann16["month"] = df_ann16["timestamp"].dt.month
    mon_sum = df_ann16.groupby(["month", "strategy"]).agg(
        mean_soc_pct=("soc_next", lambda s: s.mean() * 100.0),
        min_soc_pct=("soc_next", lambda s: s.min() * 100.0),
        curtailed_wh=("e_curtailed_wh", "sum"),
        supplied_wh=("e_supplied_wh", "sum"),
        deficit_wh=("e_deficit_wh", "sum"),
    ).reset_index()
    mon_sum.to_csv(csv_dir / "phase2c_annual16_monthly.csv", index=False)

    # Figures: Phase 2C SoC & Scheduling Comparison
    plt.rcParams.update({"font.size": 9.5, "figure.dpi": 300, "savefig.dpi": 300})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.5), constrained_layout=True)

    st_map = {
        "fixed": ("#c0392b", "--", "Conventional Fixed"),
        "battery_aware": ("#f39c12", "-.", "Battery-Aware"),
        "adaptive_solar": ("#16a085", "-", "Adaptive Solar+Battery"),
    }
    for strat, (col, ls, lbl) in st_map.items():
        sub_c = df_consec[df_consec["strategy"] == strat]
        ax1.plot(np.arange(len(sub_c)), sub_c["soc_next"] * 100.0, color=col, linestyle=ls, linewidth=1.8, label=lbl)
        sub_m = mon_sum[mon_sum["strategy"] == strat]
        ax2.plot(sub_m["month"], sub_m["min_soc_pct"], color=col, linestyle=ls, marker="o", linewidth=1.8, label=lbl)

    ax1.axhline(20.0, color="black", linestyle=":", linewidth=1.2, label="20% SoC Reserve Floor")
    ax1.set_title(f"Consecutive 5 Low-Solar Days ({ls_start}..{ls_end}) SoC")
    ax1.set_xlabel("Hour Into 5-Day Low-Solar Window (h)")
    ax1.set_ylabel("Battery SoC (%)")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8)

    ax2.axhline(20.0, color="black", linestyle=":", linewidth=1.2, label="20% Reserve")
    ax2.set_title("2024 Monthly Minimum SoC Under 16 Exposures/Day")
    ax2.set_xlabel("Month of 2024")
    ax2.set_ylabel("Monthly Min Battery SoC (%)")
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8)
    fig.savefig(fig_dir / "fig28_energy_management_soc.png", bbox_inches="tight")
    plt.close(fig)

    # Bar comparison across key scenarios
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.6), constrained_layout=True)
    key_scs = [
        "Annual_2024_16perDay",
        "AgedBatt80pct_Annual_16perDay",
        "HotAmbientPlus4C_Annual_16perDay",
    ]
    slbls = ["Annual 16/day", "Aged Batt (80%)", "+4°C Hot Climate"]
    x = np.arange(len(key_scs))
    w = 0.25
    for idx, strat in enumerate(em.STRATEGIES):
        col, _, lbl = st_map[strat]
        inf_c = [df_comp.loc[(df_comp["scenario_id"] == sid) & (df_comp["strategy"] == strat), "total_infeasible_exposures"].iloc[0] for sid in key_scs]
        util_e = [df_comp.loc[(df_comp["scenario_id"] == sid) & (df_comp["strategy"] == strat), "total_electrical_consumed_wh"].iloc[0] for sid in key_scs]
        ax1.bar(x + (idx - 1) * w, inf_c, width=w, color=col, label=lbl)
        ax2.bar(x + (idx - 1) * w, util_e, width=w, color=col, label=lbl)
    ax1.set_xticks(x)
    ax1.set_xticklabels(slbls)
    ax1.set_ylabel("Annual Infeasible Exposures (Energy + Thermal)")
    ax1.set_title("Infeasible / Failed Exposures Under High-Load Stress")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8)

    ax2.set_xticks(x)
    ax2.set_xticklabels(slbls)
    ax2.set_ylabel("Annual Electrical Energy Consumed (Wh)")
    ax2.set_title("Annual Battery Energy Consumed (Efficiency Gain)")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8)
    fig.savefig(fig_dir / "fig29_energy_scheduling_comparison.png", bbox_inches="tight")
    plt.close(fig)

    with open(sum_dir / "phase2c_energy_summary.json", "w", encoding="utf-8") as f:
        json.dump({"exec_time_s": time.perf_counter() - t0, "low5_window": [ls_start, ls_end], "results": all_rows}, f, indent=2)

    print(f"Phase 2C Completed in {time.perf_counter()-t0:.2f}s (Low-5 window: {ls_start}..{ls_end})")
    print(df_comp[["scenario_id", "strategy", "completed_exposures", "deferred_exposures", "total_infeasible_exposures", "total_electrical_consumed_wh", "min_soc_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
