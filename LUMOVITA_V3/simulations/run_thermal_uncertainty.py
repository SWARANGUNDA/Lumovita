"""LUMOVITA V3.0 Phase 2B: Thermal Uncertainty, Horizon Sweep & Monte Carlo Robustness.

1. Evaluates prediction horizon sensitivity H_p in [5, 10, 20, 40, 60] s and sensor
   noise/latency sensitivity against separated perturbed plants.
2. Runs N = 500 seeded Monte Carlo simulations (seed = 20261215) sampling assumed spreads
   for R_th, C_th, fan effectiveness, ambient T_amb, LED efficiency, thermistor noise,
   measurement latency, and battery voltage — comparing Reactive Threshold vs
   Integrated Optical-Thermal Control on identical perturbed plant draws.

Exports reports/LUMOVITA_THERMAL_UNCERTAINTY.csv and Figures 23 & 24.
"""

import os
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val
from models.integrated_optical_thermal import (
    IntegratedOpticalThermalSimulator,
    ThermalPlantPerturbations,
)

_WORKER_SIM = None


def _init_worker(params: dict) -> None:
    global _WORKER_SIM
    _WORKER_SIM = IntegratedOpticalThermalSimulator(params)


def _eval_mc_pair(task_tuple: tuple) -> list:
    k, r_sc, c_sc, fh, ta, fs, ns, lat, soc0, seed = task_tuple
    pert_k = ThermalPlantPerturbations(
        r_th_scale=float(r_sc),
        c_th_scale=float(c_sc),
        fan_health=float(fh),
        flux_scale_r=float(fs),
        flux_scale_n=float(fs),
        flux_scale_b=float(fs),
        sensor_noise_temp_std_c=float(ns),
        sensor_latency_s=int(lat),
    )
    pair_out = []
    for strat in ["reactive", "integrated_optical_thermal"]:
        r_k = _WORKER_SIM.run_episode(
            strategy=strat,
            t_amb_base_c=float(ta),
            initial_soc=float(soc0),
            perturbations=pert_k,
            seed=int(seed + k),
            grid_n=41,
        )
        r_k.pop("timeseries")
        pair_out.append({
            "sample": int(k),
            "strategy": strat,
            "r_th_scale": float(r_sc),
            "c_th_scale": float(c_sc),
            "fan_health": float(fh),
            "t_amb_c": float(ta),
            "flux_scale": float(fs),
            "sensor_noise_c": float(ns),
            "latency_s": int(lat),
            "init_soc": float(soc0),
            "max_t_hs_c": r_k["max_t_hs_c"],
            "max_t_j_c": r_k["max_t_j_c"],
            "t_hs_overshoot_c": r_k["t_hs_overshoot_c"],
            "total_violations": r_k["total_violations"],
            "achieved_fluence_j_cm2": r_k["achieved_fluence_j_cm2"],
            "fluence_error_pct": r_k["fluence_error_pct"],
            "completion_time_min": r_k["completion_time_min"],
            "total_battery_energy_wh": r_k["total_battery_energy_wh"],
            "fan_energy_wh": r_k["fan_energy_wh"],
            "feasible": r_k["feasible"],
        })
    return pair_out


def summarize(arr: np.ndarray, strategy: str, metric: str, unit: str) -> dict:
    return {
        "strategy": strategy,
        "metric": metric,
        "unit": unit,
        "n_samples": int(len(arr)),
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)),
        "median": float(np.median(arr)),
        "p5_0": float(np.percentile(arr, 5.0)),
        "p95_0": float(np.percentile(arr, 95.0)),
        "p97_5": float(np.percentile(arr, 97.5)),
        "max": float(np.max(arr)),
    }


def main() -> None:
    params = load_parameters()
    p2b = params["phase2b"]
    mc_cfg = p2b["mc_uncertainties"]
    seed = int(params["metadata"]["random_seed"])
    rng = np.random.default_rng(seed)

    sim = IntegratedOpticalThermalSimulator(params)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"
    for d in [csv_dir, fig_dir, rep_dir, sum_dir]:
        d.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.size": 9.5,
        "axes.titlesize": 10.2,
        "axes.labelsize": 9.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })

    # =========================================================================
    # 1. PREDICTION HORIZON SWEEP (H_p in [5, 10, 20, 40, 60] s) @ 35 C Mismatch
    # =========================================================================
    pert_mismatch = ThermalPlantPerturbations(
        r_th_scale=1.15,
        c_th_scale=0.90,
        fan_health=0.90,
        sensor_noise_temp_std_c=0.4,
        sensor_latency_s=3,
    )
    horizon_rows = []
    for hp in [5.0, 10.0, 20.0, 40.0, 60.0]:
        res = sim.run_episode(
            strategy="integrated_optical_thermal",
            t_amb_base_c=35.0,
            perturbations=pert_mismatch,
            horizon_s=hp,
            seed=seed,
            grid_n=41,
        )
        res.pop("timeseries")
        res["horizon_s"] = hp
        horizon_rows.append(res)

    df_hor = pd.DataFrame(horizon_rows)
    df_hor.to_csv(csv_dir / "phase2b_horizon_sweep.csv", index=False)

    # =========================================================================
    # 2. PAIRED MONTE CARLO ROBUSTNESS (N = 500 PERTURBED PLANTS)
    # =========================================================================
    n_mc = int(val(p2b, "mc_samples"))
    r_scales = np.clip(rng.normal(1.0, val(mc_cfg, "r_th_rel_std"), n_mc), 0.55, 1.60)
    c_scales = np.clip(rng.normal(1.0, val(mc_cfg, "c_th_rel_std"), n_mc), 0.60, 1.50)
    fan_eff_lo, fan_eff_hi = [float(x) for x in mc_cfg["fan_eff_range"]["value"]]
    fan_effs = rng.uniform(fan_eff_lo, fan_eff_hi, n_mc)
    t_ambs = np.clip(rng.normal(val(mc_cfg, "t_amb_nominal_mean_c"), val(mc_cfg, "t_amb_std_c"), n_mc), 18.0, 42.0)
    flux_scales = np.clip(rng.normal(1.0, val(params["phase2a"]["mc_uncertainties"], "phi_e_rel_std"), n_mc), 0.72, 1.28)
    noise_stds = rng.uniform(0.1, 0.8, n_mc)
    latencies = rng.integers(0, 7, n_mc)
    init_socs = rng.uniform(0.28, 0.92, n_mc)

    tasks = [
        (k, r_scales[k], c_scales[k], fan_effs[k], t_ambs[k], flux_scales[k], noise_stds[k], latencies[k], init_socs[k], seed)
        for k in range(n_mc)
    ]
    n_workers = min(8, os.cpu_count() or 4)
    mc_rows = []
    with ProcessPoolExecutor(max_workers=n_workers, initializer=_init_worker, initargs=(params,)) as pool:
        for pair in pool.map(_eval_mc_pair, tasks, chunksize=8):
            mc_rows.extend(pair)

    df_mc = pd.DataFrame(mc_rows)
    df_mc.to_csv(csv_dir / "phase2b_mc_thermal_samples.csv", index=False)

    sum_rows = []
    for strat in ["reactive", "integrated_optical_thermal"]:
        sub = df_mc[df_mc["strategy"] == strat]
        for col, mname, u in [
            ("max_t_hs_c", "max_heatsink_temp", "degC"),
            ("max_t_j_c", "max_junction_temp", "degC"),
            ("t_hs_overshoot_c", "heatsink_overshoot", "degC"),
            ("fluence_error_pct", "fluence_error", "%"),
            ("total_battery_energy_wh", "total_battery_energy", "Wh"),
            ("fan_energy_wh", "cooling_fan_energy", "Wh"),
            ("completion_time_min", "completion_time", "min"),
        ]:
            row = summarize(sub[col].values, strat, mname, u)
            row["feasible_rate_pct"] = float(sub["feasible"].mean() * 100.0)
            row["zero_violation_rate_pct"] = float((sub["total_violations"] == 0).mean() * 100.0)
            sum_rows.append(row)

    df_unc_sum = pd.DataFrame(sum_rows)
    df_unc_sum.to_csv(rep_dir / "LUMOVITA_THERMAL_UNCERTAINTY.csv", index=False)
    df_unc_sum.to_csv(csv_dir / "phase2b_thermal_uncertainty_summary.csv", index=False)

    # Sensitivity correlations on max_t_hs_c for Integrated strategy
    sub_int = df_mc[df_mc["strategy"] == "integrated_optical_thermal"]
    drv_cols = ["t_amb_c", "r_th_scale", "fan_health", "c_th_scale", "flux_scale", "latency_s", "sensor_noise_c"]
    drv_names = ["Ambient T_amb", "Thermal Resistance R_th", "Fan Effectiveness", "Thermal Capacitance C_th", "LED Flux Multiplier", "Sensor Latency (s)", "Sensor Noise (C)"]
    corrs = [float(np.corrcoef(sub_int[c], sub_int["max_t_hs_c"])[0, 1]) for c in drv_cols]

    with open(sum_dir / "phase2b_uncertainty_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "seed": seed,
            "n_samples": n_mc,
            "horizon_sweep": df_hor.to_dict(orient="records"),
            "mc_summary": sum_rows,
            "pearson_max_ths_drivers": dict(zip(drv_names, corrs)),
        }, f, indent=2)

    # =========================================================================
    # FIGURE 23: Thermal Uncertainty Distributions & Sensitivity Drivers
    # =========================================================================
    sub_re = df_mc[df_mc["strategy"] == "reactive"]
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.0), constrained_layout=True)

    ax = axes[0, 0]
    ax.hist(sub_re["max_t_hs_c"], bins=28, alpha=0.55, color="#e67e22", label=f"Reactive (Mean {sub_re['max_t_hs_c'].mean():.1f}°C)")
    ax.hist(sub_int["max_t_hs_c"], bins=28, alpha=0.65, color="#16a085", label=f"Integrated (Mean {sub_int['max_t_hs_c'].mean():.1f}°C)")
    ax.axvline(41.0, color="red", linestyle="--", linewidth=1.4, label="41.0°C Limit")
    ax.set_title("Peak Heatsink Temp Distribution (N=500 Perturbed Plants)")
    ax.set_xlabel("Peak Heatsink Temp $T_{hs,max}$ (°C)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[0, 1]
    ax.hist(sub_re["fluence_error_pct"], bins=28, alpha=0.55, color="#e67e22", label="Reactive (Fixed Timer)")
    ax.hist(sub_int["fluence_error_pct"], bins=28, alpha=0.65, color="#16a085", label="Integrated Opt-Thermal")
    ax.axvline(0.0, color="black", linewidth=1.0)
    ax.set_title("Incident Fluence Error Distribution (Unobserved Flux+Therm Mismatch)")
    ax.set_xlabel("Incident Fluence Error (%)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    ax.hist(sub_re["total_battery_energy_wh"], bins=28, alpha=0.55, color="#e67e22", label="Reactive")
    ax.hist(sub_int["total_battery_energy_wh"], bins=28, alpha=0.65, color="#16a085", label="Integrated Opt-Thermal")
    ax.set_title("Total Battery Energy per Session Distribution")
    ax.set_xlabel("Battery Energy Consumed (Wh)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1, 1]
    order = np.argsort(np.abs(corrs))
    y_pos = np.arange(len(drv_cols))
    cols_bar = ["#c0392b" if corrs[i] < 0 else "#1f77b4" for i in order]
    ax.barh(y_pos, [corrs[i] for i in order], color=cols_bar, alpha=0.88)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([drv_names[i] for i in order])
    ax.axvline(0.0, color="black", linewidth=0.9)
    ax.set_xlim(-1.0, 1.0)
    ax.set_title("Sensitivity on $T_{hs,max}$ (Pearson r, Integrated)")
    ax.set_xlabel("Pearson Correlation r")
    ax.grid(True, axis="x", alpha=0.25)

    fig.suptitle(f"LUMOVITA V3.0 Phase 2B — Monte Carlo Thermal-Optical Robustness (N={n_mc}, Assumed Distributions)", fontweight="bold")
    fig.savefig(fig_dir / "fig23_thermal_uncertainty_distributions.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 24: Trade-Off Between Exposure Completion, Temperature & Energy
    # =========================================================================
    df_comp = pd.read_csv(rep_dir / "LUMOVITA_THERMAL_COMPARISON.csv")
    df_35 = df_comp[df_comp["scenario_id"].isin(["AMB_35C", "S_sudden_jump_25_37C", "S_step_dist_50_80_35C"])].copy()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), constrained_layout=True)
    strat_colors = {
        "passive": "#7f8c8d",
        "constant_active": "#2980b9",
        "reactive": "#e67e22",
        "predictive_thermal": "#8e44ad",
        "integrated_optical_thermal": "#16a085",
    }
    for strat, col in strat_colors.items():
        sub_s = df_35[df_35["strategy"] == strat]
        ax1.scatter(sub_s["max_t_hs_c"], sub_s["abs_fluence_error_pct"], s=95, color=col, edgecolor="black", alpha=0.88, label=strat)
    ax1.axvline(41.0, color="red", linestyle="--", linewidth=1.2, label="41.0°C Limit")
    ax1.set_title("Fluence Accuracy vs Peak Heatsink Temp (Hot & Step Scenarios)")
    ax1.set_xlabel("Peak Heatsink Temp $T_{hs,max}$ (°C)")
    ax1.set_ylabel("|Fluence Error| (%) [Lower = Better]")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=7.6)

    # Horizon sweep trade-off on ax2
    ax2.plot(df_hor["horizon_s"], df_hor["t_hs_overshoot_c"], "o-", color="#c0392b", linewidth=1.9, label="Max Overshoot Above 41°C (°C)")
    ax2.set_xlabel("Prediction Horizon $H_p$ (s)")
    ax2.set_ylabel("Heatsink Overshoot (°C)", color="#c0392b")
    ax2.tick_params(axis="y", labelcolor="#c0392b")
    ax2.grid(True, alpha=0.25)

    ax2b = ax2.twinx()
    ax2b.plot(df_hor["horizon_s"], df_hor["total_battery_energy_wh"], "s--", color="#2980b9", linewidth=1.8, label="Battery Energy (Wh)")
    ax2b.set_ylabel("Total Battery Energy (Wh)", color="#2980b9")
    ax2b.tick_params(axis="y", labelcolor="#2980b9")
    ax2.set_title("MPC Horizon $H_p$ Trade-Off Under 35°C Plant Mismatch")
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2b.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=7.8)
    fig.savefig(fig_dir / "fig24_completion_temp_energy_tradeoff.png", bbox_inches="tight")
    plt.close(fig)

    print("Monte Carlo Robustness Summary (N=500):")
    print(df_unc_sum[["strategy", "metric", "mean", "std", "p5_0", "p95_0", "feasible_rate_pct", "zero_violation_rate_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
