"""Phase 3 Runner: 5-Configuration (A-E) Integrated Multiphysics Optimization."""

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
from models.multiphysics_optimizer import MultiphysicsOptimizer


def main() -> None:
    t0 = time.perf_counter()
    params = load_parameters()
    mo = MultiphysicsOptimizer(params)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    rep_dir = V3_ROOT / "reports"
    sum_dir = V3_ROOT / "results" / "summaries"
    for d in [csv_dir, fig_dir, rep_dir, sum_dir]:
        d.mkdir(parents=True, exist_ok=True)

    df_weights = mo.solve_weighted_geometry_sweep()
    df_weights.to_csv(csv_dir / "phase3_weighted_tradeoff_sweep.csv", index=False)

    # Select balanced weighted geometry w=(0.50, 0.35, 0.15)
    bal = df_weights.iloc[1]
    df_a_to_e = mo.evaluate_five_configurations(p_opt=float(bal["pitch_mm"]), z_opt=float(bal["working_distance_mm"]))
    df_a_to_e.to_csv(rep_dir / "LUMOVITA_FINAL_COMPARISON.csv", index=False)
    df_a_to_e.to_csv(csv_dir / "phase3_five_config_comparison.csv", index=False)

    plt.rcParams.update({"font.size": 9.5, "figure.dpi": 300, "savefig.dpi": 300})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.6), constrained_layout=True)

    xlbls = ["A: Phase 1\nBaseline", "B: Optical\nOptimized", "C: Adaptive\nOptical", "D: Opt+Th\nNom Geom", "E: Opt+Th\n+Energy"]
    x = np.arange(len(df_a_to_e))
    w = 0.36
    ax1.bar(x - w/2, df_a_to_e["abs_fluence_error_pct"], width=w, color="#c0392b", alpha=0.88, label="|Fluence Error| (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlbls, fontsize=8.5)
    ax1.set_ylabel("|Incident Fluence Error| (%)", color="#c0392b")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1b = ax1.twinx()
    ax1b.bar(x + w/2, df_a_to_e["session_energy_wh"], width=w, color="#2980b9", alpha=0.88, label="Session Energy (Wh)")
    ax1b.set_ylabel("Session Battery Energy (Wh)", color="#2980b9")
    ax1.set_title("5-Configuration Evolution (35°C + Step+30mm Stress)")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=8)

    ax2.plot(df_weights["worst_channel_cv_pct"], df_weights["m1_energy_4j_wh"], "o-", color="#16a085", lw=2.0, label="Weighted-Sum Geometries")
    for _, row in df_weights.iterrows():
        ax2.annotate(f"w=({row['w_uniformity']:.2f},{row['w_energy']:.2f})", xy=(row["worst_channel_cv_pct"], row["m1_energy_4j_wh"]), xytext=(6, 4), textcoords="offset points", fontsize=7.5)
    ax2.scatter([7.95], [0.6367], marker="s", s=80, color="red", zorder=5, label="Baseline (8mm, 50mm)")
    ax2.set_title("Normalized Weighted-Sum Trade-Offs (Non-Convex Caution)")
    ax2.set_xlabel("Worst Wavelength Channel CV (%)")
    ax2.set_ylabel("Battery Energy per 4 J/cm² (Wh)")
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=8)
    fig.savefig(fig_dir / "fig30_multiphysics_a_to_e_comparison.png", bbox_inches="tight")
    plt.close(fig)

    with open(sum_dir / "phase3_multiphysics_summary.json", "w", encoding="utf-8") as f:
        json.dump({"exec_time_s": time.perf_counter() - t0, "weights": df_weights.to_dict(orient="records"), "configs": df_a_to_e.to_dict(orient="records")}, f, indent=2)

    print(f"Phase 3 Completed in {time.perf_counter()-t0:.2f}s")
    print(df_a_to_e[["config_id", "worst_ch_cv_pct", "max_t_hs_c", "fluence_error_pct", "session_energy_wh", "annual_completed_16d", "annual_infeasible_16d"]].to_string(index=False))


if __name__ == "__main__":
    main()
