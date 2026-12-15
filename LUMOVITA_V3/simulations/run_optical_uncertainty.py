"""LUMOVITA V3.0 Phase 2A: Reproducible Monte Carlo Uncertainty Analysis.

Samples N = 1000 realizations (seed = 20261215) across 7 assumed/datasheet parameter
uncertainty distributions:
1. LED radiant flux multiplier (rel std = 0.08)
2. LED forward voltage multiplier (rel std = 0.03)
3. Viewing angle FWHM tolerance (std = 3.0 deg around 120 deg)
4. LED XY SMD placement error (std = 0.25 mm per coordinate)
5. Working distance z positioning error (std = 3.0 mm around 50 mm)
6. Thermal flux droop coefficient spread (std = 0.0008 / degC at representative Tj=45 C)
7. TPS61165 current regulation spread (rel std = 0.015 around 350.88 mA)

Outputs reports/LUMOVITA_UNCERTAINTY_RESULTS.csv, results/csv/phase2a_mc_samples.csv,
and Figure 13 (300 DPI). Explicitly treats assumed input distributions as simulation
assumptions, not empirically measured hardware distributions.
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
from models.battery import BatteryPackModel
from models.electrical import ElectricalModel
from models.optical import OpticalModel


def summarize_metric(arr: np.ndarray, name: str, unit: str) -> dict:
    """Compute exact Monte Carlo sample statistics and percentile intervals."""
    return {
        "metric": name,
        "unit": unit,
        "n_samples": int(len(arr)),
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)),
        "median": float(np.median(arr)),
        "p2_5": float(np.percentile(arr, 2.5)),
        "p5_0": float(np.percentile(arr, 5.0)),
        "p95_0": float(np.percentile(arr, 95.0)),
        "p97_5": float(np.percentile(arr, 97.5)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "iqr": float(np.percentile(arr, 75.0) - np.percentile(arr, 25.0)),
    }


def main() -> None:
    params = load_parameters()
    p2a = params["phase2a"]
    mc_cfg = p2a["mc_uncertainties"]
    seed = int(params["metadata"]["random_seed"])
    n_samples = int(val(p2a, "mc_samples"))
    rng = np.random.default_rng(seed)

    battery = BatteryPackModel(params)
    elec = ElectricalModel(params)
    opt = OpticalModel(params)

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

    sigma_phi = val(mc_cfg, "phi_e_rel_std")
    sigma_vf = val(mc_cfg, "vf_rel_std")
    sigma_ang = val(mc_cfg, "viewing_angle_std_deg")
    sigma_xy = val(mc_cfg, "xy_placement_std_mm")
    sigma_z = val(mc_cfg, "distance_z_std_mm")
    sigma_alpha = val(mc_cfg, "alpha_droop_std_per_c")
    sigma_i = val(mc_cfg, "i_reg_rel_std")

    pos_nom = opt.generate_led_positions("checkerboard")
    z_nom = val(params["optical_geometry"], "working_distance_mm")
    ang_r_nom = val(params["leds"]["red_660"], "viewing_angle_deg")
    ang_n_nom = val(params["leds"]["nir_850"], "viewing_angle_deg")
    ang_b_nom = val(params["leds"]["blue_450"], "viewing_angle_deg")
    alpha_r_nom = val(params["leds"]["red_660"], "thermal_droop_per_c")
    alpha_n_nom = val(params["leds"]["nir_850"], "thermal_droop_per_c")
    alpha_b_nom = val(params["leds"]["blue_450"], "thermal_droop_per_c")
    target_h = val(p2a, "target_fluence_research_j_cm2")
    t_j_rep = 45.0  # Representative active steady-state junction temperature ~43-45 C

    # Draw Monte Carlo samples reproducibly
    s_phi_r = np.clip(rng.normal(1.0, sigma_phi, n_samples), 0.70, 1.30)
    s_phi_n = np.clip(rng.normal(1.0, sigma_phi, n_samples), 0.70, 1.30)
    s_phi_b = np.clip(rng.normal(1.0, sigma_phi, n_samples), 0.70, 1.30)
    s_vf = np.clip(rng.normal(1.0, sigma_vf, n_samples), 0.85, 1.15)
    d_ang_r = np.clip(rng.normal(0.0, sigma_ang, n_samples), -12.0, 12.0)
    d_ang_n = np.clip(rng.normal(0.0, sigma_ang, n_samples), -12.0, 12.0)
    d_ang_b = np.clip(rng.normal(0.0, sigma_ang, n_samples), -12.0, 12.0)
    z_draw = np.clip(rng.normal(z_nom, sigma_z, n_samples), 20.0, 150.0)
    d_alpha_r = np.clip(rng.normal(0.0, sigma_alpha, n_samples), -0.0025, 0.0025)
    d_alpha_n = np.clip(rng.normal(0.0, sigma_alpha, n_samples), -0.0025, 0.0025)
    d_alpha_b = np.clip(rng.normal(0.0, sigma_alpha, n_samples), -0.0025, 0.0025)
    s_i = np.clip(rng.normal(1.0, sigma_i, n_samples), 0.92, 1.08)

    rows = []
    # Use grid_n=61 per sample for exact finite-array Lambertian evaluation across 1000 samples (< 4 s total)
    for k in range(n_samples):
        i_tot = elec.i_out_bulk * s_i[k]
        op_m1 = elec.evaluate_mode_at_operating_point("mode1", i_tot, battery.v_nom, t_j_c=25.0)
        op_m2 = elec.evaluate_mode_at_operating_point("mode2_blue", i_tot, battery.v_nom, t_j_c=25.0)

        # Apply thermal droop delta around 25 C -> 45 C + alpha perturbation
        droop_r = max(0.5, 1.0 - (alpha_r_nom + d_alpha_r[k]) * (t_j_rep - 25.0))
        droop_n = max(0.5, 1.0 - (alpha_n_nom + d_alpha_n[k]) * (t_j_rep - 25.0))
        droop_b = max(0.5, 1.0 - (alpha_b_nom + d_alpha_b[k]) * (t_j_rep - 25.0))

        # Re-scale from base_phi_25C to physical phi preserving conservation with vf scale
        phi_r = op_m1["phi_red_1_w"] * s_phi_r[k] * (droop_r / max(0.5, 1.0 - alpha_r_nom * (25.0 - 25.0)))
        phi_n = op_m1["phi_nir_1_w"] * s_phi_n[k] * droop_n
        phi_b = op_m2["phi_blue_1_w"] * s_phi_b[k] * droop_b

        # Random SMD XY placement offset per emitter (independently drawn 36x2)
        dxy = rng.normal(0.0, sigma_xy, size=(36, 2))
        all_36_k = pos_nom["all_36"] + dxy
        # Extract matching red_18 and nir_18 offsets
        idx_r = [int(np.argmin(np.linalg.norm(pos_nom["all_36"] - pr, axis=1))) for pr in pos_nom["red_18"]]
        idx_n = [int(np.argmin(np.linalg.norm(pos_nom["all_36"] - pn, axis=1))) for pn in pos_nom["nir_18"]]
        pos_k = {
            "all_36": all_36_k,
            "red_18": all_36_k[idx_r],
            "nir_18": all_36_k[idx_n],
        }

        ev = opt.evaluate_configuration(
            positions=pos_k,
            phi_red_w=phi_r,
            phi_nir_w=phi_n,
            phi_blue_w=phi_b,
            z_mm=float(z_draw[k]),
            grid_n=61,
            ang_red_deg=float(ang_r_nom + d_ang_r[k]),
            ang_nir_deg=float(ang_n_nom + d_ang_n[k]),
            ang_blue_deg=float(ang_b_nom + d_ang_b[k]),
        )
        m1_mean = ev["stats_mode1"]["mean_irradiance_mw_cm2"]
        m1_cv = ev["stats_mode1"]["cv_pct"]
        red_mean = ev["stats_red"]["mean_irradiance_mw_cm2"]
        nir_mean = ev["stats_nir"]["mean_irradiance_mw_cm2"]
        blue_mean = ev["stats_blue"]["mean_irradiance_mw_cm2"]
        t_4j_min = (target_h * 1000.0 / m1_mean) / 60.0

        # Also track electrical Vf impact on total battery power (LEDs + regulator)
        p_m1_batt_w = op_m1["p_sys_batt_w"] * (0.65 + 0.35 * s_vf[k])
        e_4j_wh = p_m1_batt_w * (t_4j_min / 60.0)

        rows.append({
            "sample": k,
            "z_mm": float(z_draw[k]),
            "s_phi_r": float(s_phi_r[k]),
            "s_phi_n": float(s_phi_n[k]),
            "s_phi_b": float(s_phi_b[k]),
            "s_vf": float(s_vf[k]),
            "s_i": float(s_i[k]),
            "d_ang_r_deg": float(d_ang_r[k]),
            "d_alpha_r_per_c": float(d_alpha_r[k]),
            "xy_rms_mm": float(np.sqrt(np.mean(np.sum(dxy**2, axis=1)))),
            "m1_mean_mw_cm2": m1_mean,
            "m1_cv_pct": m1_cv,
            "red_mean_mw_cm2": red_mean,
            "nir_mean_mw_cm2": nir_mean,
            "blue_mean_mw_cm2": blue_mean,
            "m1_time_4j_min": t_4j_min,
            "m1_energy_4j_wh": e_4j_wh,
        })

    df_mc = pd.DataFrame(rows)
    df_mc.to_csv(csv_dir / "phase2a_mc_samples.csv", index=False)

    summary_rows = [
        summarize_metric(df_mc["m1_mean_mw_cm2"].values, "mode1_mean_irradiance", "mW/cm^2"),
        summarize_metric(df_mc["m1_cv_pct"].values, "mode1_spatial_cv", "%"),
        summarize_metric(df_mc["red_mean_mw_cm2"].values, "red_660_mean_irradiance", "mW/cm^2"),
        summarize_metric(df_mc["nir_mean_mw_cm2"].values, "nir_850_mean_irradiance", "mW/cm^2"),
        summarize_metric(df_mc["blue_mean_mw_cm2"].values, "blue_451_mean_irradiance", "mW/cm^2"),
        summarize_metric(df_mc["m1_time_4j_min"].values, "mode1_time_for_4j_cm2", "min"),
        summarize_metric(df_mc["m1_energy_4j_wh"].values, "mode1_energy_for_4j_cm2", "Wh"),
    ]
    df_sum = pd.DataFrame(summary_rows)
    df_sum.to_csv(rep_dir / "LUMOVITA_UNCERTAINTY_RESULTS.csv", index=False)
    df_sum.to_csv(csv_dir / "phase2a_uncertainty_summary.csv", index=False)

    # Pearson correlation sensitivity coefficients against m1_mean_mw_cm2
    drivers = ["z_mm", "s_phi_r", "d_ang_r_deg", "s_phi_n", "s_i", "d_alpha_r_per_c", "xy_rms_mm"]
    driver_labels = ["Distance z", "Red Flux Phi_e", "Red View Angle", "NIR Flux Phi_e", "Drive Current I", "Thermal Droop alpha", "XY SMD Offset"]
    corrs = [float(np.corrcoef(df_mc[d], df_mc["m1_mean_mw_cm2"])[0, 1]) for d in drivers]

    with open(sum_dir / "phase2a_uncertainty_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "seed": seed,
            "n_samples": n_samples,
            "summary": summary_rows,
            "pearson_correlations_m1_irradiance": dict(zip(driver_labels, corrs)),
        }, f, indent=2)

    # =========================================================================
    # FIGURE 13: Monte Carlo Uncertainty Distributions & Sensitivity Drivers
    # =========================================================================
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.2), constrained_layout=True)

    # (0,0) Mode 1 Mean Irradiance Distribution
    ax = axes[0, 0]
    vals = df_mc["m1_mean_mw_cm2"].values
    ax.hist(vals, bins=32, color="#2b5c8f", alpha=0.80, edgecolor="white")
    p5, p50, p95 = np.percentile(vals, [5, 50, 95])
    ax.axvline(p50, color="black", linestyle="-", linewidth=1.8, label=f"Median: {p50:.2f}")
    ax.axvline(p5, color="red", linestyle="--", linewidth=1.4, label=f"5th–95th PI: [{p5:.2f}, {p95:.2f}]")
    ax.axvline(p95, color="red", linestyle="--", linewidth=1.4)
    ax.set_title("Mode 1 Mean Irradiance Distribution (N=1000)")
    ax.set_xlabel("Mean Irradiance (mW/cm$^2$)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    # (0,1) Mode 1 Time for 4 J/cm^2 Distribution
    ax = axes[0, 1]
    tvals = df_mc["m1_time_4j_min"].values
    ax.hist(tvals, bins=32, color="#d35400", alpha=0.80, edgecolor="white")
    tp5, tp50, tp95 = np.percentile(tvals, [5, 50, 95])
    ax.axvline(tp50, color="black", linestyle="-", linewidth=1.8, label=f"Median: {tp50:.2f} min")
    ax.axvline(tp5, color="red", linestyle="--", linewidth=1.4, label=f"5th–95th PI: [{tp5:.2f}, {tp95:.2f}]")
    ax.axvline(tp95, color="red", linestyle="--", linewidth=1.4)
    ax.set_title("Open-Loop Time Required for 4.0 J/cm$^2$ Target")
    ax.set_xlabel("Duration (min)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    # (1,0) Mode 1 Spatial CV% Distribution
    ax = axes[1, 0]
    cvvals = df_mc["m1_cv_pct"].values
    ax.hist(cvvals, bins=32, color="#27ae60", alpha=0.80, edgecolor="white")
    cp5, cp50, cp95 = np.percentile(cvvals, [5, 50, 95])
    ax.axvline(cp50, color="black", linestyle="-", linewidth=1.8, label=f"Median: {cp50:.2f}%")
    ax.axvline(cp5, color="red", linestyle="--", linewidth=1.4, label=f"5th–95th PI: [{cp5:.2f}%, {cp95:.2f}%]")
    ax.axvline(cp95, color="red", linestyle="--", linewidth=1.4)
    ax.set_title("Spatial Non-Uniformity CV (%) Distribution")
    ax.set_xlabel("Spatial CV (%)")
    ax.set_ylabel("Sample Count")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    # (1,1) Pearson Correlation Sensitivity Tornado
    ax = axes[1, 1]
    order = np.argsort(np.abs(corrs))
    y_pos = np.arange(len(drivers))
    colors = ["#c0392b" if corrs[i] < 0 else "#1f77b4" for i in order]
    ax.barh(y_pos, [corrs[i] for i in order], color=colors, alpha=0.88)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([driver_labels[i] for i in order])
    ax.axvline(0.0, color="black", linewidth=0.9)
    ax.set_xlim(-1.0, 1.0)
    ax.set_title("Linear Sensitivity (Pearson r) on Mode 1 Irradiance")
    ax.set_xlabel("Pearson Correlation Coefficient r")
    ax.grid(True, axis="x", alpha=0.25)

    fig.suptitle(f"LUMOVITA V3.0 Phase 2A — Monte Carlo Uncertainty Analysis (Assumed Distributions, N={n_samples}, Seed={seed})", fontweight="bold")
    fig.savefig(fig_dir / "fig13_monte_carlo_uncertainty.png", bbox_inches="tight")
    plt.close(fig)

    print("Monte Carlo Uncertainty Summary (Assumed Parameter Distributions):")
    print(df_sum[["metric", "unit", "mean", "std", "median", "p2_5", "p5_0", "p95_0", "p97_5"]].to_string(index=False))


if __name__ == "__main__":
    main()
