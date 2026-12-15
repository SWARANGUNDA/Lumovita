"""LUMOVITA V3.0 Phase 2A: LED Array Optimization & Optical Parametric Sweeps.

Compares 5 arrangements (striped, checkerboard, concentric, symmetric_wavelength, optimized)
under equivalent 36-LED count, 350.88 mA electrical current (Tj=25 C), and 40x40 mm target mask.
Sweeps working distance (20..150 mm) and LED pitch (4.5..16.0 mm), performs SciPy Pareto
optimization, exports datasets, and generates Figures 5, 6, 7, 8, and 12 (>= 300 DPI).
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
from models.optical_optimizer import OpticalArrayOptimizer


def main() -> None:
    params = load_parameters()
    seed = int(params["metadata"]["random_seed"])
    np.random.seed(seed)

    opt_eng = OpticalArrayOptimizer(params)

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

    pitch_nom = val(params["optical_geometry"], "pitch_mm")
    z_nom = val(params["optical_geometry"], "working_distance_mm")
    mask_half = opt_eng.opt.mask_size_mm / 2.0

    # =========================================================================
    # 1. OPTIMIZE DISCRETE WAVELENGTH PLACEMENT ON 6x6 GRID (at z=50 mm, pitch=8 mm)
    # =========================================================================
    best_red_mask, opt_info = opt_eng.optimize_discrete_wavelength_placement(
        pitch_mm=pitch_nom, z_mm=z_nom, channel_balance_weight=0.25, grid_n=61, seed=seed
    )

    # Evaluate all 5 arrangements on standard 121x121 grid
    arrangements = {
        "striped": opt_eng.opt.generate_led_positions("striped", pitch_mm=pitch_nom),
        "checkerboard": opt_eng.opt.generate_led_positions("checkerboard", pitch_mm=pitch_nom),
        "concentric": opt_eng.opt.generate_led_positions("concentric", pitch_mm=pitch_nom),
        "symmetric_wavelength": opt_eng.opt.generate_led_positions("symmetric_wavelength", pitch_mm=pitch_nom),
        "optimized": opt_info["positions"],
    }

    arr_rows = []
    raw_evals = {}
    for name, pos in arrangements.items():
        ev = opt_eng.evaluate_mode1_and_mode2(pos, name=name, pitch_mm=pitch_nom, z_mm=z_nom, grid_n=121)
        raw_evals[name] = ev.pop("_eval_raw")
        arr_rows.append(ev)

    df_arr = pd.DataFrame(arr_rows)
    df_arr.to_csv(csv_dir / "phase2a_arrangement_comparison.csv", index=False)

    # Save 2D nominal 50mm checkerboard wavelength-specific maps for Fig 5 & verification
    chk_raw = raw_evals["checkerboard"]
    TX = chk_raw["TX"]
    TY = chk_raw["TY"]
    df_maps = pd.DataFrame({
        "x_mm": TX.ravel(),
        "y_mm": TY.ravel(),
        "e_red_mw_cm2": chk_raw["e_red"].ravel(),
        "e_nir_mw_cm2": chk_raw["e_nir"].ravel(),
        "e_mode1_mw_cm2": chk_raw["e_mode1"].ravel(),
        "e_blue_mw_cm2": chk_raw["e_blue"].ravel(),
    })
    df_maps.to_csv(csv_dir / "phase2a_wavelength_maps_50mm.csv", index=False)

    # =========================================================================
    # 2. DISTANCE SWEEP (20 mm .. 150 mm) FOR CHECKERBOARD & OPTIMIZED
    # =========================================================================
    z_grid = [20.0, 25.0, 30.0, 40.0, 50.0, 60.0, 75.0, 90.0, 110.0, 130.0, 150.0]
    dist_rows = []
    for z_val in z_grid:
        ev_chk = opt_eng.evaluate_mode1_and_mode2(
            arrangements["checkerboard"], name="checkerboard", pitch_mm=pitch_nom, z_mm=z_val, grid_n=81
        )
        ev_chk.pop("_eval_raw")
        dist_rows.append(ev_chk)

        ev_opt = opt_eng.evaluate_mode1_and_mode2(
            arrangements["optimized"], name="optimized", pitch_mm=pitch_nom, z_mm=z_val, grid_n=81
        )
        ev_opt.pop("_eval_raw")
        dist_rows.append(ev_opt)

    df_dist = pd.DataFrame(dist_rows)
    df_dist.to_csv(csv_dir / "phase2a_distance_sweep.csv", index=False)

    # =========================================================================
    # 3. SPACING (PITCH) SWEEP (4.5 mm .. 16.0 mm) AT z = 50 mm
    # =========================================================================
    pitch_grid = [4.5, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.5, 15.0, 16.0]
    pitch_rows = []
    for p_val in pitch_grid:
        for lname in ["striped", "checkerboard", "concentric", "symmetric_wavelength", "optimized"]:
            if lname == "optimized":
                pos_p = opt_eng.build_positions_from_red_mask(best_red_mask, pitch_mm=p_val)
            else:
                pos_p = opt_eng.opt.generate_led_positions(lname, pitch_mm=p_val)
            ev_p = opt_eng.evaluate_mode1_and_mode2(pos_p, name=lname, pitch_mm=p_val, z_mm=z_nom, grid_n=81)
            ev_p.pop("_eval_raw")
            pitch_rows.append(ev_p)

    df_pitch = pd.DataFrame(pitch_rows)
    df_pitch.to_csv(csv_dir / "phase2a_spacing_sweep.csv", index=False)

    # =========================================================================
    # 4. SCIPY PARETO MULTI-OBJECTIVE OPTIMIZATION (pitch_mm, z_mm)
    # =========================================================================
    chk_ref = df_arr[df_arr["arrangement"] == "checkerboard"].iloc[0]
    cv_ref = float(chk_ref["m1_cv_pct"])
    e_ref = float(chk_ref["m1_energy_4j_wh"])

    weights = [0.0, 0.15, 0.30, 0.50, 0.70, 0.85, 1.0]
    pareto_rows = []
    for w in weights:
        p_res = opt_eng.optimize_continuous_geometry(
            best_red_mask,
            weight_uniformity=w,
            cv_ref_pct=cv_ref,
            energy_ref_wh=e_ref,
            pitch_init_mm=pitch_nom,
            z_init_mm=z_nom,
            grid_n=41,
        )
        p_res.pop("_eval_raw")
        pareto_rows.append(p_res)

    df_pareto = pd.DataFrame(pareto_rows)
    df_pareto.to_csv(csv_dir / "phase2a_pareto_tradeoff.csv", index=False)

    # Combined optimization summary CSV required in reports/LUMOVITA_OPTIMIZATION_RESULTS.csv
    df_arr_tagged = df_arr.copy()
    df_arr_tagged["study"] = "5_arrangement_nominal_50mm_8mm"
    df_pareto_tagged = df_pareto.copy()
    df_pareto_tagged["study"] = "scipy_pareto_continuous_pitch_z"
    df_opt_summary = pd.concat([df_arr_tagged, df_pareto_tagged], ignore_index=True)
    df_opt_summary.to_csv(rep_dir / "LUMOVITA_OPTIMIZATION_RESULTS.csv", index=False)

    # Save optimized mask coordinates summary JSON
    with open(sum_dir / "phase2a_optimization_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "seed": seed,
            "optimized_red_indices": opt_info["red_indices"],
            "arrangements_50mm": df_arr.to_dict(orient="records"),
            "pareto_solutions": df_pareto.to_dict(orient="records"),
        }, f, indent=2)

    # =========================================================================
    # FIGURE 5: Wavelength-Specific Irradiance Maps (Red 660, NIR 850, Blue 451)
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.3), constrained_layout=True)
    panels = [
        ("660 nm Red Channel (18 LEDs)", chk_raw["e_red"], "Reds", df_arr.loc[df_arr["arrangement"]=="checkerboard", "red_mean_mw_cm2"].iloc[0], df_arr.loc[df_arr["arrangement"]=="checkerboard", "red_cv_pct"].iloc[0]),
        ("850 nm NIR Channel (18 LEDs)", chk_raw["e_nir"], "Purples", df_arr.loc[df_arr["arrangement"]=="checkerboard", "nir_mean_mw_cm2"].iloc[0], df_arr.loc[df_arr["arrangement"]=="checkerboard", "nir_cv_pct"].iloc[0]),
        ("451 nm Blue Channel (36 LEDs)", chk_raw["e_blue"], "Blues", df_arr.loc[df_arr["arrangement"]=="checkerboard", "blue_mean_mw_cm2"].iloc[0], df_arr.loc[df_arr["arrangement"]=="checkerboard", "blue_cv_pct"].iloc[0]),
    ]
    for ax, (title, e_map, cmap, mean_v, cv_v) in zip(axes, panels):
        im = ax.imshow(
            e_map, extent=[-30, 30, -30, 30], origin="lower", cmap=cmap, aspect="equal"
        )
        rect = patches.Rectangle((-mask_half, -mask_half), 2 * mask_half, 2 * mask_half,
                                 linewidth=1.5, edgecolor="black", facecolor="none", linestyle="--", label="40x40 mm mask")
        ax.add_patch(rect)
        cbar = fig.colorbar(im, ax=ax, shrink=0.82)
        cbar.set_label("Irradiance (mW/cm$^2$)")
        ax.set_title(f"{title}\nMean: {mean_v:.2f} mW/cm$^2$ | CV: {cv_v:.1f}%")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.legend(loc="upper right", fontsize=7.5, framealpha=0.85)
    fig.suptitle("LUMOVITA V3.0 Phase 2A — Wavelength-Specific Spatial Irradiance Maps (z = 50 mm, pitch = 8 mm, 350.9 mA)", fontweight="bold")
    fig.savefig(fig_dir / "fig5_wavelength_irradiance_maps.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 6: Irradiance and Exposure Duration vs Working Distance (20..150 mm)
    # =========================================================================
    df_d_chk = df_dist[df_dist["arrangement"] == "checkerboard"].sort_values("working_distance_mm")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), constrained_layout=True)

    ax1.plot(df_d_chk["working_distance_mm"], df_d_chk["m1_mean_mw_cm2"], "k-o", linewidth=2.0, label="Mode 1 Total (660+850 nm)")
    ax1.plot(df_d_chk["working_distance_mm"], df_d_chk["red_mean_mw_cm2"], "r--s", linewidth=1.6, label="Red 660 nm")
    ax1.plot(df_d_chk["working_distance_mm"], df_d_chk["nir_mean_mw_cm2"], color="#6a1b9a", linestyle=":", marker="^", linewidth=1.6, label="NIR 850 nm")
    ax1.plot(df_d_chk["working_distance_mm"], df_d_chk["blue_mean_mw_cm2"], "b-.d", linewidth=1.8, label="Mode 2 Blue 451 nm")
    ax1.axvline(50.0, color="gray", linestyle="--", alpha=0.6, label="Nominal z = 50 mm")
    ax1.set_title("Mean Incident Irradiance on 40x40 mm Mask vs Distance")
    ax1.set_xlabel("Working Distance z (mm)")
    ax1.set_ylabel("Mean Irradiance (mW/cm$^2$)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8)

    ax2.plot(df_d_chk["working_distance_mm"], df_d_chk["m1_cv_pct"], "k-o", linewidth=2.0, label="Mode 1 Spatial CV (%)")
    ax2.set_xlabel("Working Distance z (mm)")
    ax2.set_ylabel("Spatial Non-Uniformity CV (%)", color="black")
    ax2.grid(True, alpha=0.3)

    ax2b = ax2.twinx()
    ax2b.plot(df_d_chk["working_distance_mm"], df_d_chk["m1_time_4j_s"] / 60.0, color="#d35400", linestyle="--", marker="s", linewidth=1.8, label="Mode 1 Time for 4 J/cm$^2$ (min)")
    ax2b.axhline(60.0, color="red", linestyle=":", linewidth=1.3, label="60 min Controller Timeout")
    ax2b.set_ylabel("Duration for 4 J/cm$^2$ Target (min)", color="#d35400")
    ax2b.tick_params(axis="y", labelcolor="#d35400")
    ax2.set_title("Spatial Uniformity & Target Fluence Duration vs Distance")

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2b.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8)
    fig.savefig(fig_dir / "fig6_irradiance_vs_distance.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 7: 5-Arrangement Comparison (Metrics + Placement Diagrams)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), constrained_layout=True)
    x = np.arange(len(df_arr))
    w_bar = 0.36
    bars1 = ax1.bar(x - w_bar/2, df_arr["m1_cv_pct"], width=w_bar, color="#2b5c8f", label="Mode 1 Total CV (%)")
    bars2 = ax1.bar(x + w_bar/2, df_arr["red_cv_pct"], width=w_bar, color="#c0392b", alpha=0.85, label="Red 660 nm Channel CV (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df_arr["arrangement"], rotation=18, ha="right")
    ax1.set_ylabel("Spatial Non-Uniformity CV (%) [Lower = Better]")
    ax1.set_title("Spatial Non-Uniformity Across 5 LED Arrangements (z=50 mm, pitch=8 mm)")
    ax1.grid(True, axis="y", alpha=0.3)
    ax1.legend(fontsize=8)
    for b in bars1:
        ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 0.3, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=7.5)

    bars3 = ax2.bar(x - w_bar/2, df_arr["m1_uniformity_min_max"], width=w_bar, color="#27ae60", label="Min/Max Uniformity Ratio")
    ax2.set_xticks(x)
    ax2.set_xticklabels(df_arr["arrangement"], rotation=18, ha="right")
    ax2.set_ylabel("Min / Max Irradiance Ratio [Higher = Better]", color="#27ae60")
    ax2.set_ylim(0, 1.0)
    ax2.grid(True, axis="y", alpha=0.3)
    ax2b = ax2.twinx()
    ax2b.plot(x + w_bar/2, df_arr["m1_mean_mw_cm2"], "ko-", linewidth=1.8, label="Mean Irradiance (mW/cm$^2$)")
    ax2b.set_ylabel("Mode 1 Mean Irradiance (mW/cm$^2$)")
    ax2b.set_ylim(5.4, 6.4)
    ax2.set_title("Min/Max Uniformity Ratio & Mean Irradiance by Arrangement")
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2b.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=8)
    fig.savefig(fig_dir / "fig7_led_arrangement_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 8: Uniformity & Mean Irradiance vs LED Spacing (Pitch 4.5..16 mm)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5), constrained_layout=True)
    styles = {
        "striped": ("#c0392b", "--", "x"),
        "checkerboard": ("#1f77b4", "-", "o"),
        "concentric": ("#2ca02c", "-.", "s"),
        "symmetric_wavelength": ("#9467bd", ":", "^"),
        "optimized": ("#d35400", "-", "D"),
    }
    for lname, (col, ls, mk) in styles.items():
        sub = df_pitch[df_pitch["arrangement"] == lname].sort_values("pitch_mm")
        ax1.plot(sub["pitch_mm"], sub["m1_cv_pct"], color=col, linestyle=ls, marker=mk, markersize=4.5, linewidth=1.7, label=lname)
        ax2.plot(sub["pitch_mm"], sub["m1_uniformity_min_max"], color=col, linestyle=ls, marker=mk, markersize=4.5, linewidth=1.7, label=lname)

    ax1.axvline(4.5, color="black", linestyle="--", linewidth=1.1, alpha=0.7, label="3535 SMD Pitch Floor (4.5 mm)")
    ax1.axvline(pitch_nom, color="gray", linestyle=":", linewidth=1.2, alpha=0.8, label="Nominal Pitch (8.0 mm)")
    ax1.set_title("Mode 1 Spatial CV (%) vs LED Pitch (z = 50 mm)")
    ax1.set_xlabel("LED Center-to-Center Pitch (mm)")
    ax1.set_ylabel("Spatial Non-Uniformity CV (%)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=7.5)

    ax2.axvline(4.5, color="black", linestyle="--", linewidth=1.1, alpha=0.7)
    ax2.axvline(pitch_nom, color="gray", linestyle=":", linewidth=1.2, alpha=0.8)
    ax2.set_title("Mode 1 Min/Max Uniformity Ratio vs LED Pitch (z = 50 mm)")
    ax2.set_xlabel("LED Center-to-Center Pitch (mm)")
    ax2.set_ylabel("Min / Max Uniformity Ratio")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=7.5)
    fig.savefig(fig_dir / "fig8_uniformity_vs_spacing.png", bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # FIGURE 12: Multi-Objective Pareto Trade-Off (CV% vs Battery Energy)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(7.6, 5.0), constrained_layout=True)
    ax.plot(df_pareto["m1_cv_pct"], df_pareto["m1_energy_4j_wh"], "o-", color="#1f77b4", linewidth=2.0, markersize=7, label="SciPy L-BFGS-B Pareto Front (pitch, z)")
    offsets = {
        0.00: (-55, 8),
        0.15: (8, -16),
        0.30: (10, -4),
        0.50: (10, 12),
        0.70: (10, 6),
        0.85: (10, 4),
        1.00: (10, -14),
    }
    for _, row in df_pareto.iterrows():
        w_val = round(float(row["weight_uniformity"]), 2)
        ox, oy = offsets.get(w_val, (6, 4))
        ax.annotate(
            f"w={w_val:.2f} (p={row['pitch_mm']:.1f}, z={row['working_distance_mm']:.0f})",
            xy=(row["m1_cv_pct"], row["m1_energy_4j_wh"]),
            xytext=(ox, oy), textcoords="offset points", fontsize=7.5,
            arrowprops=dict(arrowstyle="-", color="gray", lw=0.6)
        )
    ax.set_xlim(-0.5, 31.5)
    ax.set_ylim(0.12, 1.05)
    # Highlight Baseline 50mm 8mm checkerboard & discrete-optimized 50mm 8mm
    opt_50 = df_arr[df_arr["arrangement"] == "optimized"].iloc[0]
    ax.scatter([chk_ref["m1_cv_pct"]], [chk_ref["m1_energy_4j_wh"]], marker="s", s=85, color="red", zorder=5, label=f"Baseline Checkerboard (p=8, z=50): CV={chk_ref['m1_cv_pct']:.2f}%, E={chk_ref['m1_energy_4j_wh']:.3f} Wh")
    ax.scatter([opt_50["m1_cv_pct"]], [opt_50["m1_energy_4j_wh"]], marker="^", s=85, color="green", zorder=5, label=f"Fixed-Geometry Discrete Opt (p=8, z=50): CV={opt_50['m1_cv_pct']:.2f}%, E={opt_50['m1_energy_4j_wh']:.3f} Wh")

    ax.set_title("Multi-Objective Trade-Off: Spatial Non-Uniformity vs Energy for 4 J/cm$^2$ Target")
    ax.set_xlabel("Mode 1 Spatial Non-Uniformity CV (%) [Lower = Better]")
    ax.set_ylabel("Battery Energy per 4.0 J/cm$^2$ Session (Wh) [Lower = Better]")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    fig.savefig(fig_dir / "fig12_optimization_tradeoff_pareto.png", bbox_inches="tight")
    plt.close(fig)

    print("5-Arrangement Comparison @ z=50 mm, pitch=8 mm:")
    print(df_arr[["arrangement", "m1_mean_mw_cm2", "m1_cv_pct", "m1_uniformity_min_max", "red_cv_pct", "nir_cv_pct", "m1_energy_4j_wh"]].to_string(index=False))
    print("\nSciPy Pareto Solutions:")
    print(df_pareto[["weight_uniformity", "pitch_mm", "working_distance_mm", "m1_mean_mw_cm2", "m1_cv_pct", "m1_uniformity_min_max", "m1_energy_4j_wh"]].to_string(index=False))


if __name__ == "__main__":
    main()
