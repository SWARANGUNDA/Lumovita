# LUMOVITA V3.0 — Phase 4 Report: Uncertainty, Rank Sensitivity & 9-Case Fault Analysis

**Script:** [run_integrated_robustness.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/simulations/run_integrated_robustness.py)  
**Outputs:** [LUMOVITA_FINAL_UNCERTAINTY.csv](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_FINAL_UNCERTAINTY.csv), [LUMOVITA_FAULT_ANALYSIS.csv](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_FAULT_ANALYSIS.csv), [fig31_sensitivity_convergence.png](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig31_sensitivity_convergence.png), [fig32_eight_fault_matrix.png](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig32_eight_fault_matrix.png)  

---

## 1. Monte Carlo Convergence & Parameter Distributions (Assumed Spreads)
Sample convergence checked across `N ∈ {100, 250, 500, 1000}` confirms numerical stabilization (`opt_mean` `5.41 -> 5.37 mW/cm²`, `th_p95` `38.52 -> 38.55°C`, delta `< 0.1%` beyond `N = 500`). All parameter spreads remain explicitly distinguished between commercial datasheet ratings (`B`) and assumed Gaussian/uniform distributions (`E`).

| Domain | Metric | Unit | Samples | Mean ± Std | [5th, 95th] PI |
|---|---|---|---:|---:|---|
| Optical | Mode 1 Mean Irradiance | mW/cm² | 1,000 | 5.370 ± 0.598 | [4.432, 6.395] |
| Optical | Mode 1 Spatial CV | % | 1,000 | 8.150 ± 0.572 | [7.219, 9.100] |
| Thermal | Integrated Peak $T_{\text{hs}}$ | °C | 500 | 34.037 ± 3.672 | [27.598, 38.545] |
| Thermal | Integrated Fluence Error | % | 500 | +0.094 ± 8.390 | [-13.118, +13.413] |
| Energy | Usable Battery Capacity | Wh | 1,000 | 14.388 ± 0.579 | [13.447, 15.340] |
| Energy | Annual EAR @ 16/day | ratio | 1,000 | 1.773 ± 0.286 | [1.329, 2.296] |

## 2. Spearman Rank Sensitivity (Explicitly Not Sobol Global Sensitivity)
Ranked Spearman $|\rho|$ identifies dominant monotonic drivers:
- **Thermal Peak $T_{\text{hs}}$:** Ambient $T_{\text{amb}}$ (`+0.953`) $\gg$ Thermal Resistance $R_{\text{th}}$ (`+0.207`) $>$ Fan Effectiveness (`-0.078`).
- **Optical Mean Irradiance:** Working Distance $z$ (`-0.775`) $>$ Red Flux $\Phi_e$ (`+0.544`) $>$ Viewing Angle (`-0.176`) $>$ Drive Current (`+0.142`).

## 3. Consolidated 9-Scenario Fault & Worst-Case Matrix
- **Recovered Safely (`5/9` scenarios hit exact `4.00 J/cm²` within `<= 0.4%`):** `F2` 50% fan degradation (`38.98°C`), `F3` low voltage `< 3.28 V` (`0` `I_LIM` violations), `F5` working-distance step (`+0.01%`), `F7` thermistor `0.8°C` noise + `6 s` lag (`38.68°C`), and `F8` forced solver fault (`736` deterministic fallback grid rescues).
- **Gracefully Bounded / Negative Outcomes (`4/9`):** `F1` complete fan stop @ `35°C` (`40.74°C` safe cutoff), `F4` 5-day monsoon deficit (`64/80` vs `48/80` fixed), `F6` unobserved `-15%` LED flux loss (`-14.89%`, proves photodiode necessity), and `F9` combined `40°C + 50% fan + 3.15 V + -15% flux` worst-case corner (`40.79°C < 41.0°C` safe boundary halt).
