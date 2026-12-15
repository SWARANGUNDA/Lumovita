"""LUMOVITA V3.0: Final Consolidated Uncertainty & Robustness Synthesis.

Reuses Phase 2A 1,000-sample optical MC outputs and Phase 2B 500-sample coupled
thermal MC outputs without redundant heavy re-runs, and adds fast vectorized 1,000-sample
bootstrap uncertainty propagation for annual solar harvesting & battery capacity spread
(solar availability +/-15% annual scatter, battery usable capacity +/-4% manufacturing spread).

Exports reports/LUMOVITA_FINAL_UNCERTAINTY_SUMMARY.csv and fig27_consolidated_uncertainty.png.
Explicitly documents all distributions as assumed parameters, not experimental measurements.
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


def main() -> None:
    t0 = time.perf_counter()
    params = load_parameters()
    seed = int(params["metadata"]["random_seed"])
    rng = np.random.default_rng(seed + 777)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"

    # Load existing verified Phase 2A Optical MC + Phase 2B Thermal MC + Solar Schedule results
    df_mc_opt = pd.read_csv(csv_dir / "phase2a_mc_samples.csv")
    df_mc_th = pd.read_csv(csv_dir / "phase2b_mc_thermal_samples.csv")
    df_sol = pd.read_csv(rep_dir / "LUMOVITA_SOLAR_SCHEDULING_COMPARISON.csv")

    sol_12 = df_sol[(df_sol["scenario"] == "FullYear2024_12perDay") & (df_sol["policy"] == "adaptive")].iloc[0]
    base_harvest_wh_day = float(sol_12["total_harvest_wh"]) / 366.0
    base_e_batt_wh = float(params["battery"]["cell_capacity_ah"]["value"]) * float(params["battery"]["cells_in_parallel"]["value"]) * float(params["battery"]["v_nom_v"]["value"]) * float(params["battery"]["depth_of_discharge_usable"]["value"])

    # Vectorized 1,000-sample Energy Autonomy & Reserve Uncertainty (fast, < 10 ms)
    n_mc = 1000
    solar_mult = np.clip(rng.normal(1.0, 0.12, n_mc), 0.60, 1.40)     # Assumed inter-annual insolation / dust / tilt scatter
    batt_cap_mult = np.clip(rng.normal(1.0, 0.04, n_mc), 0.85, 1.12)   # Assumed cell capacity tolerance & fade
    e_sess_draw = df_mc_opt["m1_energy_4j_wh"].values[:n_mc]

    daily_harvest_mc = base_harvest_wh_day * solar_mult
    usable_batt_mc = base_e_batt_wh * batt_cap_mult
    supported_sessions_per_day_solar = daily_harvest_mc / e_sess_draw
    autonomy_sessions_per_charge = usable_batt_mc / e_sess_draw
    ear_at_12_per_day = daily_harvest_mc / (12.0 * e_sess_draw)

    sub_int = df_mc_th[df_mc_th["strategy"] == "integrated_optical_thermal"]

    def make_row(domain: str, metric: str, unit: str, arr: np.ndarray, note: str) -> dict:
        return {
            "domain": domain,
            "metric": metric,
            "unit": unit,
            "n_samples": int(len(arr)),
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr, ddof=1)),
            "median": float(np.median(arr)),
            "p5_0": float(np.percentile(arr, 5.0)),
            "p95_0": float(np.percentile(arr, 95.0)),
            "p2_5": float(np.percentile(arr, 2.5)),
            "p97_5": float(np.percentile(arr, 97.5)),
            "assumption_basis": note,
        }

    summary_rows = [
        make_row("Optical (Phase 2A)", "Mode 1 Mean Irradiance (z=50+/-3mm, Tj=45C)", "mW/cm^2", df_mc_opt["m1_mean_mw_cm2"].values, "Assumed normal LED flux, Vf, angle, z, XY, alpha"),
        make_row("Optical (Phase 2A)", "Mode 1 Spatial CV (%)", "%", df_mc_opt["m1_cv_pct"].values, "Assumed XY SMD & viewing-angle scatter"),
        make_row("Optical (Phase 2A)", "Open-Loop 4 J/cm^2 Time", "min", df_mc_opt["m1_time_4j_min"].values, "Derived from simulated irradiance samples"),
        make_row("Thermal (Phase 2B)", "Integrated Peak Heatsink Temp", "degC", sub_int["max_t_hs_c"].values, "Separated perturbed plant: Rth, Cth, fan, Tamb, lag, noise"),
        make_row("Thermal (Phase 2B)", "Integrated Fluence Error", "%", sub_int["fluence_error_pct"].values, "Includes unobserved 8% flux mismatch"),
        make_row("Thermal (Phase 2B)", "Integrated Fan Energy", "Wh", sub_int["fan_energy_wh"].values, "Two-tier predictive PWM control"),
        make_row("Energy (Solar+Batt)", "Daily Solar Harvest (Hyderabad +/-12%)", "Wh/day", daily_harvest_mc, "NASA POWER 2024 baseline +/-12% assumed scatter"),
        make_row("Energy (Solar+Batt)", "Battery Usable Capacity (80% DoD)", "Wh", usable_batt_mc, "14.40 Wh baseline +/-4% cell capacity tolerance"),
        make_row("Energy (Solar+Batt)", "Supported 4 J/cm^2 Sessions/Charge", "count", autonomy_sessions_per_charge, "Battery reserve autonomy under flux+capacity uncertainty"),
        make_row("Energy (Solar+Batt)", "Energy Autonomy Ratio @ 12/day", "ratio", ear_at_12_per_day, "Solar harvest / 12x daily exposure energy demand"),
    ]

    df_final_unc = pd.DataFrame(summary_rows)
    df_final_unc.to_csv(rep_dir / "LUMOVITA_FINAL_UNCERTAINTY_SUMMARY.csv", index=False)

    plt.rcParams.update({"font.size": 9.5, "figure.dpi": 300, "savefig.dpi": 300})
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)

    # (0) Optical Irradiance PI
    arr0 = df_mc_opt["m1_mean_mw_cm2"].values
    axes[0].hist(arr0, bins=28, color="#2980b9", alpha=0.82, edgecolor="white")
    p5, p50, p95 = np.percentile(arr0, [5, 50, 95])
    axes[0].axvline(p50, color="black", lw=1.6, label=f"Median {p50:.2f}")
    axes[0].axvline(p5, color="red", ls="--", label=f"5–95% [{p5:.2f}, {p95:.2f}]")
    axes[0].axvline(p95, color="red", ls="--")
    axes[0].set_title("Optical: Mode 1 Irradiance (N=1000)")
    axes[0].set_xlabel("Mean Irradiance (mW/cm²)")
    axes[0].set_ylabel("Samples")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=7.8)

    # (1) Thermal Peak T_hs PI
    arr1 = sub_int["max_t_hs_c"].values
    axes[1].hist(arr1, bins=25, color="#16a085", alpha=0.82, edgecolor="white")
    tp5, tp50, tp95 = np.percentile(arr1, [5, 50, 95])
    axes[1].axvline(tp50, color="black", lw=1.6, label=f"Median {tp50:.1f}°C")
    axes[1].axvline(tp95, color="orange", ls="--", label=f"95th Pct {tp95:.1f}°C")
    axes[1].axvline(41.0, color="red", ls=":", lw=1.4, label="41.0°C Constraint")
    axes[1].set_title("Thermal: Peak Heatsink Temp (N=500)")
    axes[1].set_xlabel("Peak Heatsink Temp (°C)")
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(fontsize=7.8)

    # (2) Energy: Sessions per Full Charge & EAR @ 12/day
    axes[2].hist(ear_at_12_per_day, bins=28, color="#8e44ad", alpha=0.82, edgecolor="white")
    ep5, ep50, ep95 = np.percentile(ear_at_12_per_day, [5, 50, 95])
    axes[2].axvline(1.0, color="red", ls=":", lw=1.4, label="EAR = 1.0 (Break-Even)")
    axes[2].axvline(ep50, color="black", lw=1.6, label=f"Median EAR {ep50:.2f} (5th: {ep5:.2f})")
    axes[2].set_title("Energy: Solar Autonomy Ratio @ 12/day (N=1000)")
    axes[2].set_xlabel("Annual Energy Autonomy Ratio (EAR)")
    axes[2].grid(True, alpha=0.25)
    axes[2].legend(fontsize=7.8)

    fig.suptitle("LUMOVITA V3.0 — Consolidated Optical, Thermal & Solar-Battery Uncertainty (Assumed Spreads)", fontweight="bold")
    fig.savefig(fig_dir / "fig27_consolidated_uncertainty.png", bbox_inches="tight")
    plt.close(fig)

    with open(sum_dir / "phase3_final_uncertainty.json", "w", encoding="utf-8") as f:
        json.dump({"exec_time_s": time.perf_counter() - t0, "summary": summary_rows}, f, indent=2)

    print(f"Completed in {time.perf_counter()-t0:.3f}s")
    print(df_final_unc[["domain", "metric", "mean", "std", "p5_0", "p95_0"]].to_string(index=False))


if __name__ == "__main__":
    main()
