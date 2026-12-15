"""LUMOVITA V3.0 Phase 2A: Comparative Adaptive vs Fixed Optical Dosimetry Experiments.

Simulates paired Fixed Baseline vs Adaptive Dosimetry controllers across:
1. Constant nominal distance (50 mm)
2. Step increase (50 -> 80 mm @ 180 s)
3. Step decrease (50 -> 30 mm @ 180 s)
4. Gradual drift (40 -> 85 mm over 900 s)
5. Random Gaussian distance perturbations (50 +/- 8 mm, seed 20261215)
6. Unmodeled LED flux bin reduction (-15% radiant output without photodiode feedback)
7. Hot field ambient with active fan fault (40 C, passive cooling -> thermal cut-off check)
8. Low-battery operation (initial SoC = 0.23, V_batt < 3.28 V -> TPS61165 0.96 A I_LIM clamp)
9. Infeasible target at far distance (z = 150 mm, target = 15.0 J/cm^2 -> timeout limit)
10. Mode 2 Blue (451 nm) step increase (50 -> 80 mm)

Exports reports/LUMOVITA_OPTICAL_COMPARISON.csv, time-series CSV, and Figures 9, 10, 11.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val
from models.adaptive_dosimetry import AdaptiveDosimetrySimulator


def main() -> None:
    params = load_parameters()
    seed = int(params["metadata"]["random_seed"])
    np.random.seed(seed)

    sim = AdaptiveDosimetrySimulator(params)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"
    for d in [csv_dir, fig_dir, rep_dir, sum_dir]:
        d.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.labelsize": 9.5,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })

    scenarios = [
        {"scenario_id": "S1_constant_50mm", "mode": "mode1", "profile_name": "constant", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S2_step_increase_50_80", "mode": "mode1", "profile_name": "step_increase", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S3_step_decrease_50_30", "mode": "mode1", "profile_name": "step_decrease", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S4_gradual_40_85", "mode": "mode1", "profile_name": "gradual", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S5_random_50_sig8", "mode": "mode1", "profile_name": "random", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S6_flux_bin_minus15pct", "mode": "mode1", "profile_name": "constant", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 0.85, "target_j": 4.0},
        {"scenario_id": "S7_fan_fault_40C", "mode": "mode1", "profile_name": "constant", "initial_soc": 0.85, "t_amb_c": 40.0, "active_cooling": False, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S8_low_batt_v_lt_3v28", "mode": "mode1", "profile_name": "constant", "initial_soc": 0.12, "soc_floor": 0.06, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
        {"scenario_id": "S9_infeasible_150mm_15J", "mode": "mode1", "profile_name": "constant_150", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 15.0},
        {"scenario_id": "S10_mode2_blue_step", "mode": "mode2_blue", "profile_name": "step_increase", "initial_soc": 0.85, "t_amb_c": 25.0, "active_cooling": True, "flux_scale": 1.0, "target_j": 4.0},
    ]

    summary_rows = []
    ts_frames = []
    key_ts_map = {}

    for sc in scenarios:
        for ctrl in ["fixed", "adaptive"]:
            out = sim.run_episode(
                controller_type=ctrl,
                mode=sc["mode"],
                layout="checkerboard",
                profile_name=sc["profile_name"],
                target_fluence_j_cm2=sc["target_j"],
                initial_soc=sc["initial_soc"],
                soc_floor=sc.get("soc_floor"),
                t_amb_c=sc["t_amb_c"],
                active_cooling=sc["active_cooling"],
                flux_scale_r=sc["flux_scale"],
                flux_scale_n=sc["flux_scale"],
                flux_scale_b=sc["flux_scale"],
                use_thermal_droop=True,
                seed=seed,
                grid_n=81,
            )
            df_ts = out.pop("timeseries")
            out["scenario_id"] = sc["scenario_id"]
            out["flux_scale"] = sc["flux_scale"]
            out["t_amb_c"] = sc["t_amb_c"]
            out["active_cooling"] = sc["active_cooling"]
            out["initial_soc"] = sc["initial_soc"]
            summary_rows.append(out)

            if sc["scenario_id"] in {"S2_step_increase_50_80", "S3_step_decrease_50_30", "S4_gradual_40_85", "S5_random_50_sig8", "S8_low_batt_v_lt_3v28"}:
                df_copy = df_ts.copy()
                df_copy["scenario_id"] = sc["scenario_id"]
                df_copy["controller"] = ctrl
                ts_frames.append(df_copy)
                key_ts_map[(sc["scenario_id"], ctrl)] = df_copy

    df_comp = pd.DataFrame(summary_rows)
    # Reorder columns nicely
    col_order = [
        "scenario_id", "controller", "mode", "profile_name", "target_fluence_j_cm2",
        "achieved_fluence_j_cm2", "achieved_red_j_cm2", "achieved_nir_j_cm2", "achieved_blue_j_cm2",
        "fluence_error_j_cm2", "fluence_error_pct", "abs_fluence_error_pct",
        "spatial_fluence_cv_pct", "spatial_fluence_min_max",
        "completion_time_s", "completion_time_min", "energy_consumed_wh",
        "max_t_j_c", "max_t_hs_c", "min_v_batt_v", "final_soc", "max_i_peak_a",
        "ilim_violations", "thermal_violations", "soc_violations", "total_violations",
        "feasible", "termination_reason", "cpu_exec_time_ms",
        "flux_scale", "t_amb_c", "active_cooling", "initial_soc",
    ]
    df_comp = df_comp[col_order]
    df_comp.to_csv(rep_dir / "LUMOVITA_OPTICAL_COMPARISON.csv", index=False)
    df_comp.to_csv(csv_dir / "phase2a_controller_comparison.csv", index=False)

    df_all_ts = pd.concat(ts_frames, ignore_index=True)
    df_all_ts.to_csv(csv_dir / "phase2a_tracking_timeseries.csv", index=False)

    with open(sum_dir / "phase2a_dosimetry_summary.json", "w", encoding="utf-8") as f:
        json.dump(df_comp.to_dict(orient="records"), f, indent=2)

    # =========================================================================
    # FIGURE 9: Fixed vs Adaptive Controller Comparison Across Scenarios
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8), constrained_layout=True)
    sc_order = [s["scenario_id"] for s in scenarios]
    short_labels = [
        "S1: Const 50mm", "S2: Step 50->80", "S3: Step 50->30", "S4: Grad 40->85",
        "S5: Rand 50+-8", "S6: Flux -15%", "S7: Fan Fault 40C", "S8: Low V <3.28V",
        "S9: Inf 150mm 15J", "S10: Blue Step"
    ]
    x = np.arange(len(sc_order))
    w_bar = 0.38

    fix_err = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="fixed"), "fluence_error_pct"].iloc[0] for sid in sc_order]
    adp_err = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="adaptive"), "fluence_error_pct"].iloc[0] for sid in sc_order]

    ax1.bar(x - w_bar/2, fix_err, width=w_bar, color="#c0392b", alpha=0.85, label="Fixed Baseline Timer")
    ax1.bar(x + w_bar/2, adp_err, width=w_bar, color="#1f77b4", alpha=0.90, label="Adaptive Dosimetry Controller")
    ax1.axhline(0.0, color="black", linewidth=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, rotation=28, ha="right", fontsize=8)
    ax1.set_ylabel("Incident Fluence Error (%) [0% = Exact Target]")
    ax1.set_title("Signed Incident Fluence Error Across 10 Stress Scenarios")
    ax1.grid(True, axis="y", alpha=0.3)
    ax1.legend(fontsize=8)

    fix_viol = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="fixed"), "total_violations"].iloc[0] for sid in sc_order]
    adp_viol = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="adaptive"), "total_violations"].iloc[0] for sid in sc_order]

    ax2.bar(x - w_bar/2, fix_viol, width=w_bar, color="#e67e22", label="Fixed Constraint Violation Ticks")
    ax2.bar(x + w_bar/2, adp_viol, width=w_bar, color="#27ae60", label="Adaptive Constraint Violation Ticks")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, rotation=28, ha="right", fontsize=8)
    ax2.set_ylabel("Violation Step Count (I_peak > 0.96 A / Thermal / SoC)")
    ax2.set_title("Hardware & Thermal Constraint Violations")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8)
    fig.savefig(fig_dir / "fig9_fixed_vs_adaptive_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 10: Time-Varying Distance & Incident Fluence Tracking (S2, S3, S4)
    # =========================================================================
    fig, axes = plt.subplots(3, 3, figsize=(13.5, 9.2), constrained_layout=True)
    plot_cases = [
        ("S2_step_increase_50_80", "S2: Step Away (50 -> 80 mm @ 180 s)"),
        ("S3_step_decrease_50_30", "S3: Step Closer (50 -> 30 mm @ 180 s)"),
        ("S4_gradual_40_85", "S4: Gradual Drift (40 -> 85 mm)"),
    ]
    for col_idx, (sid, col_title) in enumerate(plot_cases):
        ts_f = key_ts_map[(sid, "fixed")]
        ts_a = key_ts_map[(sid, "adaptive")]

        # Row 0: Working distance z(t)
        axes[0, col_idx].plot(ts_a["time_s"] / 60.0, ts_a["z_mm"], color="black", linewidth=1.8)
        axes[0, col_idx].set_title(col_title)
        if col_idx == 0:
            axes[0, col_idx].set_ylabel("Distance z (mm)")
        axes[0, col_idx].grid(True, alpha=0.3)

        # Row 1: LED Current Command & Peak Switch Current
        axes[1, col_idx].plot(ts_f["time_s"] / 60.0, ts_f["i_cmd_ma"], "r--", linewidth=1.5, label="Fixed I_LED (mA)")
        axes[1, col_idx].plot(ts_a["time_s"] / 60.0, ts_a["i_cmd_ma"], "b-", linewidth=1.8, label="Adaptive I_LED (mA)")
        if col_idx == 0:
            axes[1, col_idx].set_ylabel("Total LED Current (mA)")
        axes[1, col_idx].set_ylim(0, 400)
        axes[1, col_idx].grid(True, alpha=0.3)
        axes[1, col_idx].legend(fontsize=7.5, loc="lower left")

        # Row 2: Cumulative Incident Fluence Tracking
        axes[2, col_idx].plot(ts_f["time_s"] / 60.0, ts_f["h_tot_j_cm2"], "r--", linewidth=1.7, label="Fixed Total H")
        axes[2, col_idx].plot(ts_a["time_s"] / 60.0, ts_a["h_tot_j_cm2"], "b-", linewidth=2.0, label="Adaptive Total H")
        axes[2, col_idx].plot(ts_a["time_s"] / 60.0, ts_a["h_red_j_cm2"], color="#e74c3c", linestyle=":", linewidth=1.3, label="Adaptive Red 660")
        axes[2, col_idx].plot(ts_a["time_s"] / 60.0, ts_a["h_nir_j_cm2"], color="#8e44ad", linestyle="-.", linewidth=1.3, label="Adaptive NIR 850")
        axes[2, col_idx].axhline(4.0, color="green", linestyle="--", linewidth=1.1, label="Target 4.0 J/cm$^2$")
        axes[2, col_idx].set_xlabel("Time (min)")
        if col_idx == 0:
            axes[2, col_idx].set_ylabel("Incident Fluence (J/cm$^2$)")
        axes[2, col_idx].grid(True, alpha=0.3)
        axes[2, col_idx].legend(fontsize=7.2, loc="upper left")

    fig.suptitle("LUMOVITA V3.0 Phase 2A — Time-Varying Distance, Current Adaptation & Wavelength Fluence Tracking", fontweight="bold")
    fig.savefig(fig_dir / "fig10_time_varying_distance_fluence_tracking.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 11: Energy Consumption & Exposure Time Comparison (S1..S8, S10)
    # =========================================================================
    feas_sc = [s["scenario_id"] for s in scenarios if s["scenario_id"] not in ("S7_fan_fault_40C", "S9_infeasible_150mm_15J")]
    feas_labels = ["S1: Const", "S2: Step+", "S3: Step-", "S4: Grad", "S5: Rand", "S6: Flux-15%", "S8: Low V", "S10: Blue"]
    xf = np.arange(len(feas_sc))
    fix_e = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="fixed"), "energy_consumed_wh"].iloc[0] for sid in feas_sc]
    adp_e = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="adaptive"), "energy_consumed_wh"].iloc[0] for sid in feas_sc]
    fix_t = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="fixed"), "completion_time_min"].iloc[0] for sid in feas_sc]
    adp_t = [df_comp.loc[(df_comp["scenario_id"]==sid) & (df_comp["controller"]=="adaptive"), "completion_time_min"].iloc[0] for sid in feas_sc]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.5), constrained_layout=True)
    ax1.bar(xf - w_bar/2, fix_e, width=w_bar, color="#7f8c8d", label="Fixed Baseline Timer")
    ax1.bar(xf + w_bar/2, adp_e, width=w_bar, color="#2980b9", label="Adaptive Controller")
    ax1.set_xticks(xf)
    ax1.set_xticklabels(feas_labels, rotation=22, ha="right")
    ax1.set_ylabel("Battery Energy Consumed (Wh)")
    ax1.set_title("Battery Energy Consumption per Session")
    ax1.grid(True, axis="y", alpha=0.3)
    ax1.legend(fontsize=8)

    ax2.bar(xf - w_bar/2, fix_t, width=w_bar, color="#7f8c8d", label="Fixed Baseline Timer")
    ax2.bar(xf + w_bar/2, adp_t, width=w_bar, color="#16a085", label="Adaptive Controller")
    ax2.set_xticks(xf)
    ax2.set_xticklabels(feas_labels, rotation=22, ha="right")
    ax2.set_ylabel("Session Completion Time (min)")
    ax2.set_title("Exposure Duration Adaptation Across Scenarios")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8)
    fig.savefig(fig_dir / "fig11_energy_consumption_comparison.png", bbox_inches="tight")
    plt.close(fig)

    print("Dosimetry Controller Comparison:")
    print(df_comp[["scenario_id", "controller", "achieved_fluence_j_cm2", "fluence_error_pct", "completion_time_min", "energy_consumed_wh", "total_violations", "termination_reason"]].to_string(index=False))


if __name__ == "__main__":
    main()
