"""LUMOVITA V3.0: Adaptive Solar & Battery Scheduling Simulation Runner.

Compares Conventional Fixed Scheduling vs Adaptive Energy-Aware Scheduling across
the full-year 2024 NASA POWER Hyderabad dataset (8784 h) and representative clear-sky,
typical, and monsoon overcast days at target loads of 12 and 16 exposures/day.

Exports reports/LUMOVITA_SOLAR_SCHEDULING_COMPARISON.csv and fig25_adaptive_solar_scheduling.png.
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
from models.adaptive_solar import AdaptiveSolarScheduler


def main() -> None:
    t0 = time.perf_counter()
    params = load_parameters()
    sched = AdaptiveSolarScheduler(params)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"
    for d in [csv_dir, fig_dir, rep_dir, sum_dir]:
        d.mkdir(parents=True, exist_ok=True)

    df_yr = sched.solar.load_nasa_power_hourly()
    rep_days = sched.solar.select_representative_days(df_yr)

    rows = []
    yr_traces = {}
    for n_per_day in [12, 16]:
        for pol in ["fixed", "adaptive"]:
            tr, sm = sched.simulate_schedule(
                df_yr, policy=pol, target_sessions_per_day=n_per_day, initial_soc=0.60
            )
            sm["scenario"] = f"FullYear2024_{n_per_day}perDay"
            rows.append(sm)
            if n_per_day == 12:
                yr_traces[pol] = tr

    # Representative 3-day windows (Clear Peak, Median Typical, Heavy Monsoon P10)
    for label, date_str in [
        ("ClearPeakDay", rep_days["clear_peak_day"]),
        ("TypicalDay", rep_days["median_typical_day"]),
        ("MonsoonOvercastP10", rep_days["overcast_p10_day"]),
    ]:
        df_sub = df_yr[df_yr["date"] == date_str]
        for pol in ["fixed", "adaptive"]:
            _, sm = sched.simulate_schedule(
                df_sub, policy=pol, target_sessions_per_day=12, initial_soc=0.50
            )
            sm["scenario"] = f"{label}_{date_str}_12perDay"
            rows.append(sm)

    df_res = pd.DataFrame(rows)
    df_res.to_csv(rep_dir / "LUMOVITA_SOLAR_SCHEDULING_COMPARISON.csv", index=False)
    df_res.to_csv(csv_dir / "phase3_solar_scheduling_comparison.csv", index=False)

    # Save monthly aggregate trace for Fig 25
    tr_f = yr_traces["fixed"].copy()
    tr_a = yr_traces["adaptive"].copy()
    tr_f["month"] = tr_f["timestamp"].dt.month
    tr_a["month"] = tr_a["timestamp"].dt.month
    monthly_f = tr_f.groupby("month").agg(
        mean_soc=("soc_next", lambda s: s.mean() * 100.0),
        curtailed_wh=("e_curtailed_wh", "sum"),
        supplied_wh=("e_supplied_wh", "sum"),
        deficit_wh=("e_deficit_wh", "sum"),
    ).reset_index()
    monthly_a = tr_a.groupby("month").agg(
        mean_soc=("soc_next", lambda s: s.mean() * 100.0),
        curtailed_wh=("e_curtailed_wh", "sum"),
        supplied_wh=("e_supplied_wh", "sum"),
        deficit_wh=("e_deficit_wh", "sum"),
    ).reset_index()
    monthly_f.to_csv(csv_dir / "phase3_solar_monthly_fixed.csv", index=False)
    monthly_a.to_csv(csv_dir / "phase3_solar_monthly_adaptive.csv", index=False)

    plt.rcParams.update({"font.size": 9.5, "figure.dpi": 300, "savefig.dpi": 300})
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), constrained_layout=True)

    # (0) Monthly Mean SoC Trajectory (12 exposures/day, 2024 Hyderabad)
    axes[0].plot(monthly_f["month"], monthly_f["mean_soc"], "r--o", linewidth=1.8, label="Fixed Schedule")
    axes[0].plot(monthly_a["month"], monthly_a["mean_soc"], "g-s", linewidth=2.0, label="Adaptive Scheduler")
    axes[0].axhline(20.0, color="black", linestyle=":", label="20% SoC Reserve Floor")
    axes[0].set_title("Monthly Mean Battery SoC (12 Exposures/Day)")
    axes[0].set_xlabel("Month of 2024 (Hyderabad)")
    axes[0].set_ylabel("Mean Battery SoC (%)")
    axes[0].set_ylim(15, 102)
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8)

    # (1) Monthly Energy Supplied vs Solar Curtailed
    axes[1].bar(monthly_f["month"] - 0.18, monthly_f["curtailed_wh"], width=0.36, color="#e67e22", label="Fixed Curtailed Solar (Wh)")
    axes[1].bar(monthly_a["month"] + 0.18, monthly_a["curtailed_wh"], width=0.36, color="#27ae60", label="Adaptive Curtailed Solar (Wh)")
    axes[1].set_title("Monthly Curtailed Solar Energy (2024)")
    axes[1].set_xlabel("Month of 2024")
    axes[1].set_ylabel("Curtailed Solar Energy (Wh)")
    axes[1].grid(True, axis="y", alpha=0.25)
    axes[1].legend(fontsize=8)

    # (2) Annual Completed vs Failed Exposures (12/day & 16/day)
    yr_sub = df_res[df_res["scenario"].str.startswith("FullYear2024_")].copy()
    lbls = ["12/d Fixed", "12/d Adaptive", "16/d Fixed", "16/d Adaptive"]
    x = np.arange(len(lbls))
    comp = yr_sub["completed_exposures"].values
    infs = (yr_sub["infeasible_energy_exposures"] + yr_sub["infeasible_thermal_exposures"]).values
    axes[2].bar(x, comp, color="#2980b9", label="Completed Exposures")
    axes[2].bar(x, infs, bottom=comp, color="#c0392b", label="Infeasible (Energy/Thermal)")
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(lbls, rotation=16, ha="right")
    axes[2].set_title("Annual Completed vs Infeasible Exposures (2024)")
    axes[2].set_ylabel("Exposure Count (366 Days)")
    axes[2].grid(True, axis="y", alpha=0.25)
    axes[2].legend(fontsize=8)

    fig.suptitle("LUMOVITA V3.0 — NASA POWER 2024 Adaptive Solar & Battery Scheduling", fontweight="bold")
    fig.savefig(fig_dir / "fig25_adaptive_solar_scheduling.png", bbox_inches="tight")
    plt.close(fig)

    with open(sum_dir / "phase3_solar_scheduling_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "exec_time_s": time.perf_counter() - t0,
            "representative_days": rep_days,
            "results": df_res.to_dict(orient="records"),
        }, f, indent=2)

    print(f"Completed in {time.perf_counter()-t0:.2f}s")
    print(df_res[["scenario", "policy", "completed_exposures", "infeasible_energy_exposures", "infeasible_thermal_exposures", "solar_utilization_pct", "curtailed_solar_wh", "min_soc_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
