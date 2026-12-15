"""LUMOVITA V3.0 Phase 2B: Thermal Fault, Fan Degradation & Optimizer Fallback Simulation.

Evaluates fault and stress scenarios across control strategies:
1. F1_fan_degraded_50pct_35C: 50% cooling effectiveness degradation @ 35 C ambient
2. F2_fan_failure_t180s_30C: Complete sudden fan stop at t = 180 s @ 30 C ambient
3. F3_fan_failure_t180s_35C: Complete sudden fan stop at t = 180 s @ 35 C ambient
4. F4_restricted_vent_45pct_35C: 55% airflow restriction @ 35 C ambient
5. F5_extreme_noise_lag_35C: Heavy thermistor noise (0.8 C) + 6 s delay @ 35 C
6. F6_optimizer_forced_failure_fallback: Predictive solver fault injection testing deterministic shield

Exports reports/LUMOVITA_THERMAL_FAULT_RESULTS.csv and Figures 19 & 21.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters
from models.integrated_optical_thermal import (
    IntegratedOpticalThermalSimulator,
    ThermalPlantPerturbations,
)


def main() -> None:
    params = load_parameters()
    seed = int(params["metadata"]["random_seed"])
    np.random.seed(seed)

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

    fault_specs = [
        {
            "fault_id": "F1_fan_degraded_50pct_35C",
            "t_amb": 35.0,
            "pert": ThermalPlantPerturbations(fan_health=0.50, sensor_noise_temp_std_c=0.4, sensor_latency_s=3),
            "force_fail": False,
        },
        {
            "fault_id": "F2_fan_failure_t180s_30C",
            "t_amb": 30.0,
            "pert": ThermalPlantPerturbations(fan_health=1.0, fan_fail_at_s=180.0, sensor_noise_temp_std_c=0.4, sensor_latency_s=3),
            "force_fail": False,
        },
        {
            "fault_id": "F3_fan_failure_t180s_35C",
            "t_amb": 35.0,
            "pert": ThermalPlantPerturbations(fan_health=1.0, fan_fail_at_s=180.0, sensor_noise_temp_std_c=0.4, sensor_latency_s=3),
            "force_fail": False,
        },
        {
            "fault_id": "F4_restricted_vent_45pct_35C",
            "t_amb": 35.0,
            "pert": ThermalPlantPerturbations(ventilation_factor=0.45, sensor_noise_temp_std_c=0.4, sensor_latency_s=3),
            "force_fail": False,
        },
        {
            "fault_id": "F5_extreme_noise_lag_35C",
            "t_amb": 35.0,
            "pert": ThermalPlantPerturbations(sensor_noise_temp_std_c=0.8, sensor_latency_s=6, z_meas_noise_std_mm=3.0),
            "force_fail": False,
        },
        {
            "fault_id": "F6_optimizer_fallback_35C",
            "t_amb": 35.0,
            "pert": ThermalPlantPerturbations(sensor_noise_temp_std_c=0.4, sensor_latency_s=3),
            "force_fail": True,
        },
    ]

    fault_rows = []
    fault_ts = {}

    for fs in fault_specs:
        fid = fs["fault_id"]
        strats = ["predictive_thermal", "integrated_optical_thermal"] if fs["force_fail"] else list(sim.STRATEGIES)
        for strat in strats:
            res = sim.run_episode(
                strategy=strat,
                t_amb_base_c=fs["t_amb"],
                perturbations=fs["pert"],
                force_optimizer_failure=fs["force_fail"],
                seed=seed,
                grid_n=41,
            )
            df_ts = res.pop("timeseries")
            res["fault_id"] = fid
            fault_rows.append(res)
            if fid in ("F1_fan_degraded_50pct_35C", "F2_fan_failure_t180s_30C", "F3_fan_failure_t180s_35C", "F4_restricted_vent_45pct_35C"):
                df_c = df_ts.copy()
                df_c["fault_id"] = fid
                df_c["strategy"] = strat
                fault_ts[(fid, strat)] = df_c

    df_faults = pd.DataFrame(fault_rows)
    df_faults.to_csv(rep_dir / "LUMOVITA_THERMAL_FAULT_RESULTS.csv", index=False)
    df_faults.to_csv(csv_dir / "phase2b_thermal_faults.csv", index=False)

    df_f_ts = pd.concat(list(fault_ts.values()), ignore_index=True)
    df_f_ts.to_csv(csv_dir / "phase2b_fault_trajectories.csv", index=False)

    with open(sum_dir / "phase2b_fault_summary.json", "w", encoding="utf-8") as f:
        json.dump(df_faults.to_dict(orient="records"), f, indent=2)

    styles = {
        "passive": ("#7f8c8d", ":", "Passive"),
        "constant_active": ("#2980b9", "--", "Const Fan (100%)"),
        "reactive": ("#e67e22", "-.", "Reactive Threshold"),
        "predictive_thermal": ("#8e44ad", "-", "Predictive Thermal"),
        "integrated_optical_thermal": ("#16a085", "-", "Integrated Opt-Th"),
    }

    # =========================================================================
    # FIGURE 21: Fan Failure & Ventilation Fault Response Curves
    # =========================================================================
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.8), constrained_layout=True)
    for col_i, (fid, ftitle) in enumerate([
        ("F2_fan_failure_t180s_30C", "Sudden Fan Failure @ t=3 min (30°C Ambient)"),
        ("F1_fan_degraded_50pct_35C", "50% Fan Degradation (35°C Ambient)"),
    ]):
        for strat in ["constant_active", "reactive", "predictive_thermal", "integrated_optical_thermal"]:
            df_s = fault_ts[(fid, strat)]
            col, ls, lbl = styles[strat]
            axes[0, col_i].plot(df_s["time_s"] / 60.0, df_s["t_hs_c"], color=col, linestyle=ls, linewidth=1.8, label=lbl)
            axes[1, col_i].plot(df_s["time_s"] / 60.0, df_s["i_cmd_ma"], color=col, linestyle=ls, linewidth=1.7, label=lbl)
        if "t180s" in fid:
            axes[0, col_i].axvline(3.0, color="black", linestyle=":", linewidth=1.2, label="Fan Stall Event (t=3 min)")
            axes[1, col_i].axvline(3.0, color="black", linestyle=":", linewidth=1.2)
        axes[0, col_i].axhline(41.0, color="red", linestyle="--", linewidth=1.2, label="41.0°C Limit")
        axes[0, col_i].set_title(f"{ftitle} — Heatsink $T_{{hs}}(t)$")
        axes[0, col_i].set_ylabel("Heatsink Temp (°C)")
        axes[0, col_i].grid(True, alpha=0.25)
        axes[0, col_i].legend(fontsize=7.6)

        axes[1, col_i].set_title(f"{ftitle} — LED Current (mA)")
        axes[1, col_i].set_xlabel("Time (min)")
        axes[1, col_i].set_ylabel("LED Drive Current (mA)")
        axes[1, col_i].grid(True, alpha=0.25)
        axes[1, col_i].legend(fontsize=7.6)

    fig.suptitle("LUMOVITA V3.0 Phase 2B — Response to Fan Failure and Cooling Degradation", fontweight="bold")
    fig.savefig(fig_dir / "fig21_fan_failure_response.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 19: Thermal Constraint Compliance, Margins & Fluence Deficit Across Faults
    # =========================================================================
    f_ids = ["F1_fan_degraded_50pct_35C", "F2_fan_failure_t180s_30C", "F3_fan_failure_t180s_35C", "F4_restricted_vent_45pct_35C", "F5_extreme_noise_lag_35C"]
    f_short = ["F1: Fan 50%\n(35°C)", "F2: Fan Fail\n(30°C)", "F3: Fan Fail\n(35°C)", "F4: Vent 45%\n(35°C)", "F5: Lag+Noise\n(35°C)"]
    x = np.arange(len(f_ids))
    width = 0.16

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.7), constrained_layout=True)
    for s_idx, strat in enumerate(sim.STRATEGIES):
        col, _, lbl = styles[strat]
        peak_ths = [df_faults.loc[(df_faults["fault_id"] == fid) & (df_faults["strategy"] == strat), "max_t_hs_c"].iloc[0] for fid in f_ids]
        abs_err = [df_faults.loc[(df_faults["fault_id"] == fid) & (df_faults["strategy"] == strat), "abs_fluence_error_pct"].iloc[0] for fid in f_ids]
        offset = (s_idx - 2.0) * width
        ax1.bar(x + offset, peak_ths, width=width, color=col, label=lbl)
        ax2.bar(x + offset, abs_err, width=width, color=col, label=lbl)

    ax1.axhline(41.0, color="red", linestyle="--", linewidth=1.3, label="41.0°C Safety Constraint")
    ax1.set_xticks(x)
    ax1.set_xticklabels(f_short, fontsize=8.5)
    ax1.set_ylim(30.0, 42.5)
    ax1.set_ylabel("Peak Heatsink Temperature (°C)")
    ax1.set_title("Peak Heatsink Temp vs 41.0°C Constraint Under Faults")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=7.4, loc="lower left")

    ax2.set_xticks(x)
    ax2.set_xticklabels(f_short, fontsize=8.5)
    ax2.set_ylabel("|Delivered Fluence Error| (%) [Due to Cutoff/Droop]")
    ax2.set_title("Fluence Shortfall / Delivery Accuracy Under Faults")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=7.4, loc="upper right")
    fig.savefig(fig_dir / "fig19_thermal_constraint_violations.png", bbox_inches="tight")
    plt.close(fig)

    print("Thermal Fault Results:")
    print(df_faults[["fault_id", "strategy", "max_t_hs_c", "t_hs_overshoot_c", "time_above_limits_s", "achieved_fluence_j_cm2", "fallback_count", "termination_reason"]].to_string(index=False))


if __name__ == "__main__":
    main()
