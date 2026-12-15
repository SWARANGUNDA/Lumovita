"""LUMOVITA V3.0 Phase 2B: Thermal Strategy Comparison & Ambient Sweep Simulation.

Evaluates all 5 control strategies (passive, constant_active, reactive, predictive_thermal,
integrated_optical_thermal) across:
- Ambient sweep: 20, 25, 30, 35, 40, 45 C
- Sudden ambient step jump (25 -> 37 C @ 180 s with sensor noise + latency)
- Continuous 60-minute thermal soak (32 C)
- Repeated 3x 4.0 J/cm^2 sessions (120 s cooling rests @ 33 C)
- Variable working distance + hot ambient (step 50->80 mm @ 35 C)
- Combined low battery (<3.28 V I_LIM) + 35 C ambient stress
- Phase 2A Optimized geometry (p=9.814 mm, z=20 mm @ 35 C)
- Plant-controller mismatch (+20% Rth, -15% Cth, -8% flux, 3s lag, 0.4 C noise @ 35 C)

Exports reports/LUMOVITA_THERMAL_COMPARISON.csv and Figures 14, 15, 16, 17, 18, 20, 22.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val
from models.integrated_optical_thermal import (
    IntegratedOpticalThermalSimulator,
    ThermalPlantPerturbations,
)


def draw_architecture_diagram(fig_path: Path) -> None:
    """Create publication-grade block schematic of the Phase 2B optical-thermal loop (Fig 14)."""
    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#eaf2f8", ec="#2471a3"):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.1,rounding_size=0.12",
            facecolor=fc, edgecolor=ec, linewidth=1.6
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="top", fontweight="bold", fontsize=9.2, color="#1b2631")
        ax.text(x + w / 2, y + h / 2 - 0.12, body, ha="center", va="center", fontsize=8.0, color="#2c3e50")

    def arrow(x1, y1, x2, y2, label="", lx=0.0, ly=0.14):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#2c3e50", lw=1.4))
        if label:
            ax.text(0.5 * (x1 + x2) + lx, 0.5 * (y1 + y2) + ly, label,
                    ha="center", va="center", fontsize=7.6, color="#1a5276",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    box(0.4, 3.2, 2.7, 1.5, "Phase 2A Optical Dosimetry",
        "Measured Distance z_meas(t)\nTarget Fluence H_target = 4 J/cm²\nI_des(z), Trapezoidal H(t)",
        fc="#e8f8f5", ec="#117864")
    box(4.2, 3.1, 3.4, 1.65, "Predictive Thermal Controller",
        "Causal H_p=20s 3-Node Rollout\nSciPy SLSQP (u_fan, I_cmd)\n+ Fallback Shield & Safety Cutoff",
        fc="#ebf5fb", ec="#1f618d")
    box(8.7, 3.0, 2.9, 1.8, "Separated Physical Plant",
        "TPS61165 Boost (I_peak <= 0.96 A)\n36-LED Finite Array + Fan PWM\n3-Node RK4 (T_j, T_hs, T_air) + R/C Pert.",
        fc="#fef9e7", ec="#b7950b")
    box(8.7, 0.6, 2.9, 1.4, "Battery & Solar Autonomy Base",
        "1S2P 18650 Pack (18 Wh / 14.4 Wh)\nTerminal ESR Voltage V_batt(SoC)\nSoC >= 20% Reserve Limit",
        fc="#f9ebea", ec="#922b21")
    box(4.2, 0.7, 3.4, 1.3, "Telemetry Delay & Noise Channel",
        "Sensor Latency (0..6 s FIFO Buffer)\nThermistor Noise (sigma_T)\nNo Access to Future T_amb or R_th",
        fc="#f4ecf7", ec="#7d3c98")

    arrow(3.15, 3.95, 4.15, 3.95, "I_des(z)")
    arrow(7.65, 3.95, 8.65, 3.95, "u_fan, I_cmd")
    arrow(10.15, 2.95, 10.15, 2.05, "P_sys, V_batt", lx=0.75, ly=0.0)
    arrow(8.65, 3.3, 7.65, 1.35, "True States", lx=0.45, ly=-0.2)
    arrow(4.15, 1.35, 1.75, 3.15, "z_meas, T_j_obs", lx=-0.55, ly=-0.1)
    arrow(5.9, 2.05, 5.9, 3.05, "T_obs(t-delay)", lx=0.72, ly=0.0)
    arrow(8.65, 1.25, 7.65, 3.35, "V_batt, I_max", lx=-0.45, ly=0.15)

    ax.set_title("LUMOVITA V3.0 Phase 2B — Integrated Predictive Optical-Thermal Control Architecture",
                 fontweight="bold", fontsize=11.0, pad=8)
    fig.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)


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

    draw_architecture_diagram(fig_dir / "fig14_thermal_control_architecture.png")

    all_rows = []
    saved_ts = {}

    # =========================================================================
    # 1. AMBIENT TEMPERATURE SWEEP: 20, 25, 30, 35, 40, 45 C (Nominal geometry)
    # =========================================================================
    amb_temps = [20.0, 25.0, 30.0, 35.0, 40.0, 45.0]
    default_pert = ThermalPlantPerturbations(
        sensor_noise_temp_std_c=val(params["phase2b"], "sensor_noise_temp_std_c"),
        sensor_latency_s=int(val(params["phase2b"], "sensor_latency_s")),
    )

    for t_amb in amb_temps:
        for strat in sim.STRATEGIES:
            res = sim.run_episode(
                strategy=strat,
                t_amb_base_c=t_amb,
                perturbations=default_pert,
                seed=seed,
                grid_n=41,
            )
            df_ts = res.pop("timeseries")
            res["scenario_id"] = f"AMB_{int(t_amb)}C"
            all_rows.append(res)
            if t_amb == 35.0:
                df_c = df_ts.copy()
                df_c["scenario_id"] = "AMB_35C"
                df_c["strategy"] = strat
                saved_ts[("AMB_35C", strat)] = df_c

    # =========================================================================
    # 2. TRANSIENT, REPEATED CYCLE, CONTINUOUS, AND MISMATCH SCENARIOS
    # =========================================================================
    stress_specs = [
        {
            "scenario_id": "S_sudden_jump_25_37C",
            "kwargs": dict(ambient_profile_name="sudden_jump", t_amb_base_c=25.0, perturbations=default_pert),
        },
        {
            "scenario_id": "S_continuous_60min_32C",
            "kwargs": dict(t_amb_base_c=32.0, continuous_mode=True, continuous_duration_s=3600.0, perturbations=default_pert),
        },
        {
            "scenario_id": "S_repeated_3cycles_33C",
            "kwargs": dict(t_amb_base_c=33.0, n_cycles=3, rest_between_cycles_s=120.0, perturbations=default_pert),
        },
        {
            "scenario_id": "S_step_dist_50_80_35C",
            "kwargs": dict(t_amb_base_c=35.0, distance_profile_name="step_increase", perturbations=default_pert),
        },
        {
            "scenario_id": "S_low_batt_v3v28_35C",
            "kwargs": dict(t_amb_base_c=35.0, initial_soc=0.12, soc_floor=0.06, perturbations=default_pert),
        },
        {
            "scenario_id": "S_pareto_20mm_35C",
            "kwargs": dict(t_amb_base_c=35.0, layout="checkerboard", pitch_mm=9.814, z_nom_mm=20.0, distance_profile_name="constant", perturbations=default_pert),
        },
        {
            "scenario_id": "S_plant_mismatch_35C",
            "kwargs": dict(
                t_amb_base_c=35.0,
                perturbations=ThermalPlantPerturbations(
                    r_th_scale=1.20,
                    c_th_scale=0.85,
                    fan_health=0.90,
                    flux_scale_r=0.92,
                    flux_scale_n=0.92,
                    flux_scale_b=0.92,
                    sensor_noise_temp_std_c=0.4,
                    sensor_latency_s=3,
                    z_meas_noise_std_mm=2.0,
                ),
            ),
        },
    ]

    for spec in stress_specs:
        sid = spec["scenario_id"]
        for strat in sim.STRATEGIES:
            kw = dict(spec["kwargs"])
            # For Pareto constant z=20, build constant z=20 trajectory explicitly
            if sid == "S_pareto_20mm_35C":
                kw["z_profile"] = np.full(3601, 20.0)
            res = sim.run_episode(strategy=strat, seed=seed, grid_n=41, **kw)
            df_ts = res.pop("timeseries")
            res["scenario_id"] = sid
            all_rows.append(res)
            if sid in ("S_sudden_jump_25_37C", "S_repeated_3cycles_33C", "S_step_dist_50_80_35C", "S_pareto_20mm_35C", "S_plant_mismatch_35C"):
                df_c = df_ts.copy()
                df_c["scenario_id"] = sid
                df_c["strategy"] = strat
                saved_ts[(sid, strat)] = df_c

    df_comp = pd.DataFrame(all_rows)
    df_comp.to_csv(rep_dir / "LUMOVITA_THERMAL_COMPARISON.csv", index=False)
    df_comp.to_csv(csv_dir / "phase2b_thermal_comparison.csv", index=False)

    df_ts_all = pd.concat(list(saved_ts.values()), ignore_index=True)
    df_ts_all.to_csv(csv_dir / "phase2b_controller_trajectories.csv", index=False)

    # Color & label styling across all 5 strategies
    styles = {
        "passive": ("#7f8c8d", ":", "Passive Cooling"),
        "constant_active": ("#2980b9", "--", "Constant Fan (100%)"),
        "reactive": ("#e67e22", "-.", "Reactive Threshold"),
        "predictive_thermal": ("#8e44ad", "-", "Predictive Thermal (Fixed Timer)"),
        "integrated_optical_thermal": ("#16a085", "-", "Integrated Optical-Thermal"),
    }

    # =========================================================================
    # FIGURE 15: Temperature-Time Comparison Across All 5 Controllers
    # =========================================================================
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.0), constrained_layout=True)
    for col_i, (sid, stitle) in enumerate([
        ("AMB_35C", "35°C Hot Clinic Ambient (4 J/cm²)"),
        ("S_sudden_jump_25_37C", "Sudden Ambient Step (25 -> 37°C @ 3 min)"),
    ]):
        for strat in sim.STRATEGIES:
            df_s = saved_ts[(sid, strat)]
            col, ls, lbl = styles[strat]
            lw = 2.1 if "integrated" in strat else 1.7
            axes[0, col_i].plot(df_s["time_s"] / 60.0, df_s["t_hs_c"], color=col, linestyle=ls, linewidth=lw, label=lbl)
            axes[1, col_i].plot(df_s["time_s"] / 60.0, df_s["t_j_c"], color=col, linestyle=ls, linewidth=lw, label=lbl)
        axes[0, col_i].axhline(41.0, color="red", linestyle="--", linewidth=1.2, label="41.0°C Heatsink Constraint")
        axes[0, col_i].set_title(f"{stitle} — Heatsink $T_{{hs}}(t)$")
        axes[0, col_i].set_ylabel("Heatsink Temp $T_{hs}$ (°C)")
        axes[0, col_i].grid(True, alpha=0.25)
        axes[0, col_i].legend(fontsize=7.6, loc="lower right")

        axes[1, col_i].set_title(f"{stitle} — LED Junction $T_j(t)$")
        axes[1, col_i].set_xlabel("Time (min)")
        axes[1, col_i].set_ylabel("LED Junction Temp $T_j$ (°C)")
        axes[1, col_i].grid(True, alpha=0.25)
        axes[1, col_i].legend(fontsize=7.6, loc="lower right")
    fig.suptitle("LUMOVITA V3.0 Phase 2B — Dynamic Temperature Profiles Across Thermal Control Strategies", fontweight="bold")
    fig.savefig(fig_dir / "fig15_temperature_time_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 16: Predicted vs Simulated Plant Temperature & Prediction Error
    # =========================================================================
    # Run explicit prediction trace for Integrated controller on mismatched 35C plant
    pred_ctrl = sim._build_controller("predictive_thermal")
    df_mis = saved_ts[("S_plant_mismatch_35C", "integrated_optical_thermal")].copy().reset_index(drop=True)
    one_step_pred_hs = [df_mis["t_hs_c"].iloc[0]]
    for idx in range(len(df_mis) - 1):
        r0 = df_mis.iloc[idx]
        act = pred_ctrl.compute_action(
            r0["t_j_c"], r0["t_hs_c"], r0["t_air_c"], r0["t_amb_c"],
            i_des_a=r0["i_cmd_ma"]/1000.0 if r0["i_cmd_ma"]>0 else 0.35,
            i_min_a=0.07, i_max_a=0.351, v_batt_v=r0["v_batt_v"]
        )
        one_step_pred_hs.append(act.pred_t_hs_next_c)
    err_pred = np.array(one_step_pred_hs) - df_mis["t_hs_c"].values

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), constrained_layout=True)
    t_m = df_mis["time_s"] / 60.0
    ax1.plot(t_m, df_mis["t_hs_c"], "k-", linewidth=2.0, label="Simulated Plant $T_{hs}$ (+20% $R_{th}$, -15% $C_{th}$)")
    ax1.plot(t_m, one_step_pred_hs, "c--", linewidth=1.6, label="Nominal MPC 1-Step Prediction $\\hat{T}_{hs}$")
    ax1.axhline(41.0, color="red", linestyle=":", linewidth=1.1, label="41.0°C Constraint")
    ax1.set_title("Plant-vs-Controller Thermal Tracking Under Mismatch")
    ax1.set_xlabel("Time (min)")
    ax1.set_ylabel("Heatsink Temp (°C)")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8)

    rmse_v = float(np.sqrt(np.mean(err_pred[1:]**2)))
    ax2.plot(t_m, err_pred, color="#8e44ad", linewidth=1.4, label=f"1-Step Error (RMSE = {rmse_v:.3f}°C)")
    ax2.axhline(0.0, color="black", linewidth=0.9)
    ax2.set_title("1-Step Heatsink Prediction Error Under Plant Mismatch")
    ax2.set_xlabel("Time (min)")
    ax2.set_ylabel("Residual $\\hat{T}_{hs} - T_{hs,plant}$ (°C)")
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8.5)
    fig.savefig(fig_dir / "fig16_predicted_vs_plant_temperature.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 17: Ambient Temperature Sweep vs Max Device Temperatures
    # =========================================================================
    df_amb = df_comp[df_comp["scenario_id"].str.startswith("AMB_")].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.5), constrained_layout=True)
    for strat in sim.STRATEGIES:
        sub = df_amb[df_amb["strategy"] == strat].sort_values("t_amb_base_c")
        col, ls, lbl = styles[strat]
        ax1.plot(sub["t_amb_base_c"], sub["max_t_hs_c"], color=col, linestyle=ls, marker="o", linewidth=1.8, label=lbl)
        ax2.plot(sub["t_amb_base_c"], sub["achieved_fluence_j_cm2"], color=col, linestyle=ls, marker="s", linewidth=1.8, label=lbl)
    ax1.axhline(41.0, color="red", linestyle="--", linewidth=1.3, label="41.0°C Limit (Infeasible Above)")
    ax1.set_title("Peak Heatsink Temperature vs Ambient Temperature")
    ax1.set_xlabel("Ambient Temperature (°C)")
    ax1.set_ylabel("Peak Heatsink Temp $T_{hs,max}$ (°C)")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=7.8)

    ax2.axhline(4.0, color="green", linestyle="--", linewidth=1.2, label="Target Fluence (4.0 J/cm²)")
    ax2.set_title("Achieved Optical Fluence vs Ambient Temperature (45°C Infeasible)")
    ax2.set_xlabel("Ambient Temperature (°C)")
    ax2.set_ylabel("Achieved Fluence (J/cm²)")
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=7.8)
    fig.savefig(fig_dir / "fig17_ambient_vs_max_temperature.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 18: Fan PWM Speed & LED Current Control Response
    # =========================================================================
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), constrained_layout=True)
    for col_i, (sid, stitle) in enumerate([
        ("S_sudden_jump_25_37C", "Sudden Jump 25 -> 37°C"),
        ("S_repeated_3cycles_33C", "Repeated 3x 4 J/cm² Cycles (33°C)"),
    ]):
        for strat in ["constant_active", "reactive", "predictive_thermal", "integrated_optical_thermal"]:
            df_s = saved_ts[(sid, strat)]
            col, ls, lbl = styles[strat]
            axes[0, col_i].plot(df_s["time_s"] / 60.0, df_s["u_fan"] * 100.0, color=col, linestyle=ls, linewidth=1.6, label=lbl)
            axes[1, col_i].plot(df_s["time_s"] / 60.0, df_s["i_cmd_ma"], color=col, linestyle=ls, linewidth=1.6, label=lbl)
        axes[0, col_i].set_title(f"{stitle} — Cooling Fan PWM (%)")
        axes[0, col_i].set_ylabel("Fan PWM Duty (%)")
        axes[0, col_i].set_ylim(-5, 110)
        axes[0, col_i].grid(True, alpha=0.25)
        axes[0, col_i].legend(fontsize=7.6)
        axes[1, col_i].set_title(f"{stitle} — Controlled LED Current (mA)")
        axes[1, col_i].set_xlabel("Time (min)")
        axes[1, col_i].set_ylabel("LED Total Current (mA)")
        axes[1, col_i].set_ylim(-15, 380)
        axes[1, col_i].grid(True, alpha=0.25)
        axes[1, col_i].legend(fontsize=7.6)
    fig.suptitle("LUMOVITA V3.0 Phase 2B — Coordinated Fan PWM & Current Control Trajectories", fontweight="bold")
    fig.savefig(fig_dir / "fig18_fan_and_current_control_response.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 20: Stacked Energy Consumption Breakdown (25°C vs 35°C)
    # =========================================================================
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), constrained_layout=True)
    short_s = ["Passive", "Const Fan", "Reactive", "Pred Therm", "Integ Opt-Th"]
    x = np.arange(len(sim.STRATEGIES))
    for ax_i, sid_t in enumerate(["AMB_25C", "AMB_35C"]):
        sub = df_comp[df_comp["scenario_id"] == sid_t].set_index("strategy").loc[list(sim.STRATEGIES)]
        led_e = sub["led_energy_wh"].values
        fan_e = sub["fan_energy_wh"].values
        drv_bal_e = np.maximum(0.0, sub["total_battery_energy_wh"].values - led_e - fan_e)
        axes[ax_i].bar(x, led_e, color="#e74c3c", label="LED Optical + Die Power (Wh)")
        axes[ax_i].bar(x, drv_bal_e, bottom=led_e, color="#f39c12", label="Boost + Ballast Loss (Wh)")
        axes[ax_i].bar(x, fan_e, bottom=led_e + drv_bal_e, color="#3498db", label="Cooling Fan + TPS61023 (Wh)")
        axes[ax_i].set_xticks(x)
        axes[ax_i].set_xticklabels(short_s, rotation=18, ha="right")
        axes[ax_i].set_ylabel("Energy Consumed (Wh)")
        axes[ax_i].set_title(f"Battery Energy Breakdown ({sid_t.replace('AMB_', '')})")
        axes[ax_i].grid(True, axis="y", alpha=0.25)
        axes[ax_i].legend(fontsize=7.8)
    fig.savefig(fig_dir / "fig20_thermal_energy_consumption.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 22: Integrated Optical-Thermal Tracking (Nominal 50mm vs Pareto 20mm @ 35C)
    # =========================================================================
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.5), constrained_layout=True)
    for ax_i, (sid, stitle) in enumerate([
        ("S_step_dist_50_80_35C", "Variable Distance (50->80 mm) @ 35°C Ambient"),
        ("S_pareto_20mm_35C", "Phase 2A Optimized Geometry (p=9.81mm, z=20mm) @ 35°C"),
    ]):
        for strat in ["constant_active", "reactive", "predictive_thermal", "integrated_optical_thermal"]:
            df_s = saved_ts[(sid, strat)]
            col, ls, lbl = styles[strat]
            axes[ax_i].plot(df_s["time_s"] / 60.0, df_s["h_tot_j_cm2"], color=col, linestyle=ls, linewidth=1.9, label=lbl)
        axes[ax_i].axhline(4.0, color="green", linestyle="--", linewidth=1.2, label="Research Target 4.0 J/cm²")
        axes[ax_i].set_title(stitle)
        axes[ax_i].set_xlabel("Time (min)")
        axes[ax_i].set_ylabel("Delivered Incident Fluence (J/cm²)")
        axes[ax_i].grid(True, alpha=0.25)
        axes[ax_i].legend(fontsize=7.8)
    fig.savefig(fig_dir / "fig22_integrated_optical_exposure_tracking.png", bbox_inches="tight")
    plt.close(fig)

    with open(sum_dir / "phase2b_thermal_comparison_summary.json", "w", encoding="utf-8") as f:
        json.dump(df_comp.to_dict(orient="records"), f, indent=2)

    print("Key Thermal Comparison Scenarios (Selected):")
    sub_print = df_comp[df_comp["scenario_id"].isin(["AMB_25C", "AMB_35C", "AMB_45C", "S_sudden_jump_25_37C", "S_step_dist_50_80_35C", "S_plant_mismatch_35C"])]
    print(sub_print[["scenario_id", "strategy", "max_t_hs_c", "t_hs_overshoot_c", "achieved_fluence_j_cm2", "fluence_error_pct", "total_battery_energy_wh", "total_violations", "termination_reason"]].to_string(index=False))


if __name__ == "__main__":
    main()
