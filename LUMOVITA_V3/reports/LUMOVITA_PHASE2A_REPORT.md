# LUMOVITA V3.0 — Phase 2A Completion Report: Adaptive Optical Dosimetry and LED Array Optimization

**Project:** LUMOVITA V3.0 Computational Research Platform  
**Author / Primary Lead:** Gunda Swaran (`swarangunda023@gmail.com`)  
**Completion Scope:** Phase 2A Only (Simulation-Based Verification & Optimization)  
**Random Seed:** `20261215` (fully deterministic)

---

## 1. Executive Summary

Phase 2A extends the verified Phase 1 computational baseline of `LUMOVITA_V3` into a closed-loop **adaptive optical dosimetry framework**, a **5-arrangement optical array optimization suite**, and a **1,000-sample Monte Carlo uncertainty model**. All outputs are generated strictly from `config/parameters.json` and executable Python models (`numpy`, `scipy`, `pandas`, `matplotlib`), preserving all historical V1.0 documentation, archived V2.0 files, and Phase 1 deliverables without breaking any Phase 1 regression checks (**20/20 total pytest checks passed**).

Key quantitative findings (simulation-only):
1. **Step 0 Baseline Gate & TPS61165 Hardware Constraint:** Keeping TPS61165 peak switch current strictly $\le 0.96\text{ A}$ (guaranteed datasheet minimum $I_{\text{LIM}}$) restricts maximum safe LED current below $V_{\text{batt}} = 3.28\text{ V}$ in Mode 1 ($6.60\text{ V}$) down to `299.6 mA` at `3.00 V` (and below $3.18\text{ V}$ in Mode 2 Blue $6.20\text{ V}$ down to `320.0 mA` at `3.00 V`). Normal Phase 1 scheduling (`SoC >= 0.20`, $V_{\text{oc}} \ge 3.44\text{ V}$) remains safely inside full `350.9 mA` headroom.
2. **5-Arrangement Optical Optimization (`z = 50 mm, pitch = 8.0 mm, 36 LEDs, 350.88 mA`):** Seeded discrete slot optimization (`optimized`) converged to perimeter Red (`18x 660 nm`) + interior NIR (`18x 850 nm`), matching `symmetric_wavelength` and reducing Mode 1 spatial non-uniformity **CV from `7.95%` (checkerboard) / `8.16%` (striped) / `8.77%` (concentric) down to `7.07%`** (min/max uniformity ratio improved from `0.688` to `0.716`), at a `4.3%` session energy trade-off (`0.664 Wh` vs `0.637 Wh`).
3. **SciPy Multi-Objective Pareto Optimization (`L-BFGS-B` over `pitch_mm`, `z_mm`):** Jointly optimizing LED pitch ($4.5\text{–}16.0\text{ mm}$) and distance ($20\text{–}150\text{ mm}$) yields a Pareto optimum at balance weight $w = 0.50$ (`pitch = 9.81 mm, z = 20.0 mm`) with **`CV = 2.34%`**, `min/max = 0.883`, `E_mean = 10.82 mW/cm^2`, and **`0.346 Wh` per `4.0 J/cm^2` target** — lowering non-uniformity and battery energy simultaneously compared to baseline `(8 mm, 50 mm)`.
4. **Adaptive Dosimetry vs Fixed Open-Loop Timer (`4.0 J/cm^2` research target):** Across dynamic distance disturbances (`step_increase`, `step_decrease`, `gradual`, `random`), the closed-loop controller keeps delivered fluence error $\le 0.13\%$ versus `-38.87%` to `+61.45%` under the open-loop fixed timer. At close range (`S3_step_decrease`), `CTRL` dimming saves **26.6% battery energy** (`0.460 Wh` vs `0.627 Wh`). Under deep discharge ($V_{\text{batt}} < 3.28\text{ V}$, `S8`), adaptive current clamping avoids all `679` TPS61165 $I_{\text{LIM}}$ violation ticks experienced by the fixed driver. Crucially, negative-result test `S6` (`-15%` unmodeled LED flux bin loss) still leaves `-14.89%` error without optical photodiode feedback, proving hardware irradiance sensing is necessary to close flux-bin uncertainty.
5. **Monte Carlo Uncertainty (`N = 1000`, Assumed Distributions):** Under combined optical, electrical, placement, distance, and thermal-droop parameter spreads at representative active $T_j = 45^\circ\text{C}$, Mode 1 mean irradiance averages **`5.37 +/- 0.60 mW/cm^2`** (`5th–95th percentile interval: [4.43, 6.39] mW/cm^2`), requiring `12.57 +/- 1.39 min` (`[10.43, 15.04] min`) for `4.0 J/cm^2`, with working-distance uncertainty dominating variance (Pearson $r = -0.775$).

---

## 2. Step 0 Verification Gate Outcomes

- **Phase 1 Test Integrity:** Executed `python -m pytest -v LUMOVITA_V3/tests` prior to edits (11/11 PASS) and after all Phase 1 extensions + Phase 2A modules (**20/20 PASS**).
- **TPS61165 Switch Current Limit Constraint Implemented in [models/electrical.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/electrical.py):** Added `max_tps61165_current_a()` and `evaluate_mode_at_operating_point()`. Below `V_batt = 3.28 V` (Mode 1) and `3.18 V` (Mode 2), switch peak current exceeds guaranteed minimum $I_{\text{LIM}} = 0.96\text{ A}$ at nominal `350.88 mA`, so the adaptive controller dynamically derates output current down to `~299.6 mA @ 3.00 V`.
- **NASA POWER Dataset Verified:** Confirmed `LUMOVITA_V3/data/raw/nasa_power_hyderabad_2024_hourly.json` covers all `8784` local-time hours of leap-year 2024 at `(17.385 N, 78.487 E, 494.59 m)` with zero missing values and verified `Wh/m^2` units.

---

## 3. Governing Equations & Controller Algorithms

### 3.1 Full Finite-Array Lambertian Superposition
For emitter subset $\mathcal{S}_\lambda$ at center coordinates $(x_i, y_i)$ and target pixel $(X, Y)$ separated by working distance $z$:
$$r_i(X,Y,z) = \sqrt{(X - x_i)^2 + (Y - y_i)^2 + z^2}, \qquad \cos\theta_i = \frac{z}{r_i(X,Y,z)}$$
$$E_\lambda(X,Y,z, I, T_j) = 1000 \sum_{i \in \mathcal{S}_\lambda} \Phi_{e,\lambda}(I_i, T_j) \cdot \frac{m_\lambda + 1}{2\pi r_{i,\text{cm}}^2} \cdot \left(\frac{z}{r_i}\right)^{m_\lambda} \quad [\text{mW/cm}^2]$$
where Lambertian order $m_\lambda = -\ln(2)/\ln(\cos(\theta_{1/2})) = 1.0$ for $\text{FWHM} = 120^\circ$, and $\Phi_{e,\lambda}(I, T_j)$ incorporates electrical WPE scaling and AlGaInP / AlGaAs / InGaN thermal droop from `ElectricalModel`.

### 3.2 Coupled Electro-Thermal-Dosimetry Integration
At each discrete control tick $\Delta t = 1.0\text{ s}$:
1. **Voltage & Safe Current Window:** Query terminal voltage $V_{\text{batt}}(\text{SoC}, I_{\text{batt}})$ and compute $I_{\text{allow}} = \min(I_{\text{hw}}, 0.992 \cdot I_{\text{max}, I_{\text{LIM}}=0.96\text{ A}}(V_{\text{batt}}))$, with soft linear thermal throttling starting at $T_{\text{hs}} \ge 39.5^\circ\text{C}$.
2. **Distance-Adaptive `CTRL` Dimming:** When $z_{\text{meas}}(t) < z_{\text{nom}}$ produces $E(I_{\text{allow}}) > E_{\text{ref}}(50\text{ mm})$, SciPy `brentq` solves $E(z_{\text{meas}}, I_{\text{cmd}}, T_j) = E_{\text{ref}}$ within $[0.20 I_{\text{hw}}, I_{\text{allow}}]$.
3. **Sub-Stepped RK4 Thermal Network:** Integrates the coupled 3-node thermal ODE (`10` substeps of `0.1 s` per `1.0 s` tick) for $T_j$, $T_{\text{hs}}$, and $T_{\text{air}}$.
4. **Trapezoidal Fluence Quadrature & Wavelength Accounting:**
   $$H_\lambda(t_{k+1}) = H_\lambda(t_k) + \frac{E_\lambda(t_k) + E_\lambda(t_{k+1})}{2} \cdot 10^{-3}\,\Delta t \quad [\text{J/cm}^2]$$
   with $H_{\text{Mode1}} = H_{\text{Red}} + H_{\text{NIR}}$ verified to $<10^{-10}\text{ J/cm}^2$.
5. **Infeasibility Detection:** Controller terminates and flags failure cleanly upon hitting $T_{\text{hs}} \ge 41.0^\circ\text{C}$ (`INFEASIBLE_THERMAL_LIMIT`), $\text{SoC} \le \text{SoC}_{\text{floor}}$ or $V_{\text{batt}} < 3.00\text{ V}$ (`INFEASIBLE_BATTERY_DEPLETED`), or $t \ge 3600\text{ s}$ (`INFEASIBLE_TIMEOUT`).

---

## 4. Optimization Results Summary (`LUMOVITA_OPTIMIZATION_RESULTS.csv`)

### 4.1 Five-Arrangement Comparison (`z = 50 mm, pitch = 8.0 mm, 36 LEDs, 350.88 mA`)

| Arrangement | Mode 1 Mean (mW/cm^2) | Mode 1 CV (%) | Min/Max Ratio | Red 660 CV (%) | NIR 850 CV (%) | Energy / 4 J/cm^2 (Wh) |
|---|---:|---:|---:|---:|---:|---:|
| `striped` | 5.871 | 8.161 | 0.667 | 9.003 | 9.003 | 0.637 |
| `checkerboard` | 5.871 | 7.950 | 0.688 | 7.952 | 7.952 | 0.637 |
| `concentric` | 6.115 | 8.767 | 0.664 | 9.734 | 5.829 | 0.611 |
| `symmetric_wavelength` | 5.627 | 7.068 | 0.716 | 5.829 | 9.734 | 0.664 |
| `optimized` (seed 20261215) | 5.627 | 7.068 | 0.716 | 5.829 | 9.734 | 0.664 |

*Physical insight:* Discrete pairwise-swap hill climbing independently rediscovered the symmetric perimeter-Red / interior-NIR layout because Red emits ~2.55x more radiant power per diode than NIR; weighting stronger emitters toward the array boundary flattens edge roll-off across the `40 x 40 mm` central mask.

### 4.2 SciPy L-BFGS-B Continuous Multi-Objective Pareto Solutions (`pitch_mm`, `working_distance_mm`)

| Weight $w$ (Uniformity) | Optimal Pitch (mm) | Optimal $z$ (mm) | Mode 1 Mean (mW/cm^2) | Mode 1 CV (%) | Min/Max Ratio | Energy / 4 J/cm^2 (Wh) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 4.500 | 20.000 | 19.984 | 29.275 | 0.247 | 0.187 |
| 0.15 | 8.802 | 20.000 | 12.538 | 4.262 | 0.779 | 0.298 |
| 0.30 | 9.508 | 20.000 | 11.321 | 2.666 | 0.856 | 0.330 |
| **0.50 (Balanced)** | **9.814** | **20.000** | **10.818** | **2.343** | **0.883** | **0.346** |
| 0.70 | 10.608 | 22.170 | 9.185 | 1.918 | 0.912 | 0.407 |
| 0.85 | 12.671 | 28.222 | 6.280 | 1.271 | 0.944 | 0.595 |
| 1.00 | 16.000 | 37.761 | 3.848 | 0.775 | 0.966 | 0.972 |

---

## 5. Fixed vs Adaptive Controller Comparison (`LUMOVITA_OPTICAL_COMPARISON.csv`)

| Scenario | Fixed Fluence (J/cm^2) | Fixed Error (%) | Adaptive Fluence (J/cm^2) | Adaptive Error (%) | Fixed / Adaptive Energy (Wh) | Violations (Fix / Adp) | Adaptive Outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| `S1_constant_50mm` | 3.954 | -1.14 | 4.005 | +0.13 | 0.627 / 0.635 | 0 / 0 | `TARGET_FLUENCE_REACHED` |
| `S2_step_increase_50_80` | 2.445 | -38.87 | 4.000 | +0.01 | 0.627 / 1.141 | 0 / 0 | `TARGET_FLUENCE_REACHED` |
| `S3_step_decrease_50_30` | 6.458 | +61.45 | 4.004 | +0.09 | 0.627 / **0.460** | 0 / 0 | `TARGET_FLUENCE_REACHED` |
| `S4_gradual_40_85` | 3.427 | -14.31 | 4.002 | +0.05 | 0.627 / 0.859 | 0 / 0 | `TARGET_FLUENCE_REACHED` |
| `S5_random_50_sig8` | 4.045 | +1.13 | 4.005 | +0.12 | 0.627 / 0.638 | 0 / 0 | `TARGET_FLUENCE_REACHED` |
| `S6_flux_bin_minus15pct` | 3.361 | -15.97 | **3.404** | **-14.89** | 0.627 / 0.635 | 0 / 0 | *Negative finding: unobservable bin drift* |
| `S7_fan_fault_40C` | 0.307 | -92.34 | 0.333 | -91.68 | 0.042 / 0.047 | 1 / 1 | `INFEASIBLE_THERMAL_LIMIT` |
| `S8_low_batt_v_lt_3v28` | 3.953 | -1.19 | 4.003 | +0.09 | 0.679 / 0.691 | **679 / 0** | `TARGET_FLUENCE_REACHED` |
| `S9_infeasible_150mm_15J` | 2.283 | -84.78 | 3.231 | -78.46 | 2.355 / 3.336 | 0 / 0 | `INFEASIBLE_TIMEOUT` |
| `S10_mode2_blue_step` | 2.771 | -30.73 | 4.004 | +0.11 | 0.382 / 0.628 | 0 / 0 | `TARGET_FLUENCE_REACHED` |

---

## 6. Monte Carlo Uncertainty Summary (`LUMOVITA_UNCERTAINTY_RESULTS.csv`, $N=1000$, Assumed Distributions)

| Metric | Unit | Mean | Std | Median | [2.5%, 97.5%] PI | [5%, 95%] PI |
|---|---|---:|---:|---:|---|---|
| Mode 1 Mean Irradiance | mW/cm^2 | 5.370 | 0.598 | 5.340 | [4.313, 6.600] | [4.432, 6.395] |
| Mode 1 Spatial CV | % | 8.150 | 0.572 | 8.137 | [7.070, 9.277] | [7.219, 9.100] |
| Red 660 nm Irradiance | mW/cm^2 | 3.849 | 0.484 | 3.824 | [3.008, 4.870] | [3.095, 4.676] |
| NIR 850 nm Irradiance | mW/cm^2 | 1.521 | 0.187 | 1.510 | [1.181, 1.914] | [1.243, 1.845] |
| Blue 451 nm Irradiance | mW/cm^2 | 8.829 | 1.107 | 8.836 | [6.757, 11.156] | [7.066, 10.738] |
| Mode 1 Time for 4 J/cm^2 | min | 12.568 | 1.390 | 12.484 | [10.101, 15.457] | [10.426, 15.041] |
| Mode 1 Energy for 4 J/cm^2 | Wh | 0.704 | 0.077 | 0.698 | [0.565, 0.858] | [0.586, 0.834] |

Linear sensitivity (Pearson $r$ against Mode 1 irradiance): Working distance $z$ ($r = -0.775$) > Red flux $\Phi_e$ ($+0.544$) > NIR flux $\Phi_e$ ($+0.186$) > Red viewing angle ($-0.176$) > Drive current $I$ ($+0.142$) > Thermal droop $\alpha$ ($-0.121$) > SMD XY placement error ($-0.018$).

---

## 7. Verification & Generated Artifacts

- **Test Execution:** `python -m pytest -v LUMOVITA_V3/tests` -> **20 passed, 0 failed** (`11` Phase 1 + `9` Phase 2A tests).
- **Generated Figures (>= 300 DPI in `results/figures/`):**
  - `fig5_wavelength_irradiance_maps.png`
  - `fig6_irradiance_vs_distance.png`
  - `fig7_led_arrangement_comparison.png`
  - `fig8_uniformity_vs_spacing.png`
  - `fig9_fixed_vs_adaptive_comparison.png`
  - `fig10_time_varying_distance_fluence_tracking.png`
  - `fig11_energy_consumption_comparison.png`
  - `fig12_optimization_tradeoff_pareto.png`
  - `fig13_monte_carlo_uncertainty.png`
