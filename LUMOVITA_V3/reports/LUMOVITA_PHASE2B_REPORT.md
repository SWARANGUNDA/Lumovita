# LUMOVITA V3.0 — Phase 2B Completion Report: Predictive Thermal Management and Adaptive Optical-Thermal Control

**Project:** LUMOVITA V3.0 Computational Research Platform  
**Author / Primary Lead:** Gunda Swaran (`swarangunda023@gmail.com`)  
**Completion Scope:** Phase 2B Only (Simulation-Based Predictive Thermal Management)  
**Random Seed:** `20261215` (deterministic per-sample execution)  
**Verification Status:** **28 / 28 automated pytest checks passing** (`11` Phase 1 + `9` Phase 2A + `8` Phase 2B)

---

## 1. Executive Summary

Phase 2B extends `LUMOVITA_V3` by integrating a separated-plant dynamic 3-node thermal network, continuous variable-speed cooling fan model, and constrained receding-horizon predictive thermal controller (`SciPy SLSQP` + deterministic fallback shield) directly with the Phase 2A distance-adaptive optical dosimetry framework. Every simulation derives strictly from [parameters.json](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/config/parameters.json) and distinguishes research constraints ($T_{\text{hs}} \le 41.0^\circ\text{C}$, $T_j \le 85.0^\circ\text{C}$, $T_{\text{air}} \le 50.0^\circ\text{C}$) from certified skin safety limits or clinical prescriptions.

Key verified outcomes:
1. **Step 0 Phase 2A Audit Gate:**
   - Independently reproduced Phase 2A improvements: discrete layout optimization reduced combined Mode 1 spatial CV by `-11.10%` (`7.950% -> 7.068%`); Pareto `w = 0.50` reduced session energy `-45.73%` (`0.6367 -> 0.3456 Wh`); close-range `CTRL` dimming (`S3`) saved `-26.61%` energy (`0.6270 -> 0.4601 Wh`).
   - Uncovered critical wavelength-specific distortion at the `20 mm` Pareto boundary: while combined Mode 1 CV dropped to `2.34%` at `(p=9.814 mm, z=20 mm)`, individual **660 nm Red CV jumped to `15.95%` (`min/max=0.551`)** and **850 nm NIR CV jumped to `19.44%` (`min/max=0.367`)** relative to balanced checkerboard (`8.14%` uniformly across channels at `z=20 mm` and `7.95%` at `z=50 mm`).
   - Quantified controller-plant inflation: adaptive tracking error rises from `+0.012%` (ideal matched) to `-0.155%` (with `2.5 mm` range noise) and `-9.577%` under real `-10%/-8%` unmodeled optical flux mismatch.
2. **Coordinated Strategy Performance (`AMB_25C` & `AMB_35C`):**
   - At `25°C` ambient, `integrated_optical_thermal` keeps the fan OFF (`T_hs = 31.12°C << 41.0°C`), cutting total battery energy **`17.4%` vs `constant_active`** (`0.520 Wh` vs `0.630 Wh`), while cutting thermal-droop fluence error from `-2.54%` (passive/reactive/predictive fixed timer) down to **`+0.12%`**.
   - At `35°C` hot ambient, `passive` trips thermal cutoff early (`2.174 J/cm²`, `-45.65%`); `reactive` reaches `37.12°C` with `-6.85%` error; `integrated_optical_thermal` holds `T_hs_max = 38.56°C` cleanly and delivers **`4.0006 J/cm²` (`+0.016%`)** using `0.551 Wh` (`12.5%` less battery draw than `constant_active`).
3. **Combined Optical-Thermal Stress (`S_step_dist_50_80_35C`, `S_low_batt_v3v28_35C`, `S_plant_mismatch_35C`):**
   - Under simultaneous `50 -> 80 mm` distance step + `35°C` ambient, open-loop thermal strategies deliver `-42.3%` to `-42.7%` under-exposure whereas `integrated_optical_thermal` tracks **`3.9988 J/cm²` (`-0.030%`)** at `38.57°C`.
   - Under separated plant mismatch (`+20% R_th, -15% C_th, -8% flux, 3 s lag, 2 mm noise @ 35°C`), `integrated_optical_thermal` preserves `0.0°C` overshoot (`38.98°C`, `RMSE = 0.399°C`) and outperforms open-loop thermal baselines (`-8.19%` vs `-14.38%.. -15.22%`), cleanly bounded by the unobserved `-8%` flux mismatch.
4. **Honest Negative Results & Infeasibilities:**
   - **Ambient >= `41°C` (`AMB_45C`):** Physically impossible for forced ambient air to cool heatsink below ambient; all 5 controllers immediately flag `INFEASIBLE_THERMAL_LIMIT` (`0.0 J/cm²`).
   - **Severe Unmodeled Vent Restriction (`F4_restricted_vent_45pct_35C`):** Non-adaptive nominal MPC underestimates cooling degradation initially compared with full-gain `reactive` threshold cooling, triggering conservative safety pre-abort at `40.65°C` (`2.48 J/cm²`) while `reactive` (`38.79°C`, `3.65 J/cm²`) and `constant_active` (`38.75°C`, `3.70 J/cm²`) complete the fixed timer — demonstrating why an online thermal-resistance estimator is recommended for future adaptive MPC.
5. **Monte Carlo Robustness (`N = 500`, Assumed Distributions):** Across 500 perturbed plants (`T_amb`, `R_th`, `C_th`, `fan_health`, `flux`, `noise`, `latency`), `integrated_optical_thermal` eliminates the `-4.02%` thermal-droop bias of `reactive` (`+0.09% ± 8.39%` vs `-4.02% ± 8.44%`), reduces mean cooling fan energy by **`83.5%`** (`0.00107 Wh` vs `0.00649 Wh`), and keeps heatsink overshoot strictly at `0.000°C` (`99.2%` feasible vs `99.6%` reactive), with `T_amb` dominating peak temperature variance (`r = +0.953`).

---

## 2. Governing Equations & Predictive Control Architecture

### 2.1 Variable Forced-Convection Conductance & Fan Power Model (Category E Hypothetical)
With PWM cooling duty $u_{\text{fan}} \in \{0\} \cup [0.25, 1.0]$, effective cooling ratio $u_{\text{eff}} = u_{\text{fan}} \cdot \eta_{\text{fan}}$ interpolates seamlessly between Phase 1 passive and active endpoints:
$$g_x(u_{\text{eff}}) = \left[g_{x,\text{passive}} + \left(g_{x,\text{active}} - g_{x,\text{passive}}\right) u_{\text{eff}}^{0.7}\right] \cdot \gamma_{\text{vent}} \qquad (x \in \{\text{hs-amb}, \text{air-amb}\})$$
$$P_{\text{fan,batt}}(u) = \frac{P_{\text{fan,max}}\,u^{2.2}}{\eta_{\text{TPS61023}}}, \qquad P_{\text{fan,loss}}(u) = P_{\text{fan,batt}}(u) - P_{\text{fan,max}}\,u^{2.2}$$
Sub-stepped RK4 integrates the coupled 3-node ODE (`10` substeps per tick) while verifying $|Q_{\text{gen}} - Q_{\text{amb}} - \Delta U_{\text{th}}| \le 6 \times 10^{-6}\text{ J}$ per step across all runs.

### 2.2 Causal Receding-Horizon Optimizer (`PredictiveThermalController`)
Over horizon $H_p = 20\text{ s}$ from noisy, delayed observations `(t_j_obs, t_hs_obs, t_air_obs)` buffered through an integer delay FIFO (`sensor_latency_s`):
$$\min_{I \in [I_{\min}, I_{\text{allow}}],\, u \in \{0\}\cup[0.25,1]} \; 40\left(\frac{I - I_{\text{des}}}{I_{\text{hw}}}\right)^2 + 1.2\frac{P_{\text{fan,batt}}(u)}{P_{\text{fan,max}}} + 18\,\Delta T_{\text{cool}}^2 + 600\,\Delta T_{\text{hs}}^2 + 80\,\Delta T_j^2 + 80\,\Delta T_{\text{air}}^2$$
where Tier-1 cooling onset activates gently above $\hat{T}_{\text{hs}} > 38.2^\circ\text{C}$ ($\Delta T_{\text{cool}}$) and Tier-2 hard current dimming activates above $40.4^\circ\text{C}$ ($\Delta T_{\text{hs}}$). Exact KKT optimality ($J = 0$ at passive $u=0, I=I_{\text{des}}$) avoids unnecessary solver overhead in cool scenarios, warm-started `SLSQP` handles active thermal regimes, and `_fallback_grid_control` engages seamlessly upon any solver fault (`F6`: `736/736` ticks recovered at `38.50°C`, `3.9996 J/cm²`).

---

## 3. Numerical Comparison Results

### 3.1 Ambient & Stress Benchmarks ([LUMOVITA_THERMAL_COMPARISON.csv](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_THERMAL_COMPARISON.csv))

| Scenario | Strategy | Peak $T_{\text{hs}}$ (°C) | Overshoot (°C) | Achieved Fluence (J/cm²) | Fluence Error (%) | Battery Energy (Wh) | Fan Energy (Wh) | Termination |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `AMB_25C` | `constant_active` | 26.67 | 0.00 | 3.954 | -1.14 | 0.630 | 0.1234 | `FIXED_TIMER_EXPIRED` |
| `AMB_25C` | `reactive` | 31.08 | 0.00 | 3.899 | -2.54 | 0.506 | 0.0000 | `FIXED_TIMER_EXPIRED` |
| `AMB_25C` | `integrated_optical_thermal` | 31.12 | 0.00 | 4.005 | +0.12 | 0.520 | 0.0000 | `TARGET_FLUENCE_REACHED` |
| `AMB_35C` | `passive` | 40.00 | 0.00 | 2.174 | -45.65 | 0.297 | 0.0000 | `INFEASIBLE_THERMAL_LIMIT` |
| `AMB_35C` | `constant_active` | 36.70 | 0.00 | 3.734 | -6.66 | 0.630 | 0.1234 | `FIXED_TIMER_EXPIRED` |
| `AMB_35C` | `reactive` | 37.12 | 0.00 | 3.726 | -6.85 | 0.547 | 0.0408 | `FIXED_TIMER_EXPIRED` |
| `AMB_35C` | `predictive_thermal` | 38.56 | 0.00 | 3.699 | -7.53 | 0.509 | 0.0037 | `FIXED_TIMER_EXPIRED` |
| `AMB_35C` | `integrated_optical_thermal` | 38.56 | 0.00 | 4.001 | +0.02 | 0.551 | 0.0041 | `TARGET_FLUENCE_REACHED` |
| `AMB_45C` | All 5 Strategies | 45.00 | 4.00 | 0.000 | -100.00 | 0.000 | 0.0000 | `INFEASIBLE_THERMAL_LIMIT` |
| `S_step_dist_50_80_35C` | `reactive` | 37.12 | 0.00 | 2.305 | -42.37 | 0.547 | 0.0408 | `FIXED_TIMER_EXPIRED` |
| `S_step_dist_50_80_35C` | `integrated_optical_thermal` | 38.57 | 0.00 | 3.999 | -0.03 | 1.001 | 0.0086 | `TARGET_FLUENCE_REACHED` |
| `S_pareto_20mm_35C` | `integrated_optical_thermal` | 38.43 | 0.00 | 4.007 | +0.17 | 0.253 | 0.0011 | `TARGET_FLUENCE_REACHED` |
| `S_plant_mismatch_35C` | `reactive` | 37.54 | 0.00 | 3.418 | -14.54 | 0.558 | 0.0517 | `FIXED_TIMER_EXPIRED` |
| `S_plant_mismatch_35C` | `integrated_optical_thermal` | 38.98 | 0.00 | 3.672 | -8.19 | 0.553 | 0.0052 | `TARGET_FLUENCE_REACHED` |

### 3.2 Hardware & Fault Stressors ([LUMOVITA_THERMAL_FAULT_RESULTS.csv](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_THERMAL_FAULT_RESULTS.csv))

| Fault Scenario | Strategy | Peak $T_{\text{hs}}$ (°C) | Achieved Fluence (J/cm²) | Fallback Calls | Outcome |
|---|---|---:|---:|---:|---|
| `F1_fan_degraded_50pct_35C` | `passive` | 40.00 | 2.174 | 0 | `INFEASIBLE_THERMAL_LIMIT` |
| `F1_fan_degraded_50pct_35C` | `integrated_optical_thermal` | 38.98 | 4.004 | 0 | `TARGET_FLUENCE_REACHED` |
| `F2_fan_failure_t180s_30C` | `integrated_optical_thermal` | 36.23 | 4.001 | 0 | `TARGET_FLUENCE_REACHED` |
| `F3_fan_failure_t180s_35C` | `reactive` / `integrated` | 39.77 / 40.74 | 3.260 / 2.976 | 0 / 0 | `FIXED_TIMER_EXPIRED` / `INFEASIBLE_THERMAL_LIMIT` |
| `F4_restricted_vent_45pct_35C` | `reactive` / `integrated` | 38.79 / 40.65 | 3.652 / 2.477 | 0 / 0 | `FIXED_TIMER_EXPIRED` / `INFEASIBLE_THERMAL_LIMIT` |
| `F5_extreme_noise_lag_35C` | `integrated_optical_thermal` | 38.68 | 3.984 | 0 | `TARGET_FLUENCE_REACHED` |
| `F6_optimizer_fallback_35C` | `integrated_optical_thermal` | 38.50 | 4.000 | 736 | `TARGET_FLUENCE_REACHED` |

### 3.3 Paired Monte Carlo Robustness (`N = 500`, Assumed Distributions — [LUMOVITA_THERMAL_UNCERTAINTY.csv](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_THERMAL_UNCERTAINTY.csv))

| Metric | Unit | Reactive Mean ± Std | Reactive [5th, 95th] | Integrated Mean ± Std | Integrated [5th, 95th] |
|---|---|---:|---|---:|---|
| Peak Heatsink Temp | °C | 33.08 ± 2.89 | [27.59, 36.93] | 34.04 ± 3.67 | [27.60, 38.55] |
| Heatsink Overshoot | °C | 0.000 ± 0.000 | [0.000, 0.000] | 0.000 ± 0.000 | [0.000, 0.000] |
| Incident Fluence Error | % | -4.02 ± 8.44 | [-17.02, +8.97] | **+0.09 ± 8.39** | [-13.12, +13.41] |
| Cooling Fan Energy | Wh | 0.00649 ± 0.0165 | [0.0000, 0.0365] | **0.00107 ± 0.0052** | [0.0000, 0.0035] |
| Total Battery Energy | Wh | 0.517 ± 0.019 | [0.506, 0.547] | 0.536 ± 0.020 | [0.514, 0.559] |
| Feasible Rate | % | 99.6% | — | 99.2% | — |

Sensitivity drivers on Peak Heatsink Temperature (`integrated_optical_thermal`, Pearson $r$): Ambient $T_{\text{amb}}$ (`+0.953`) > Thermal Resistance $R_{\text{th}}$ (`+0.207`) > Fan Effectiveness (`-0.078`) > Thermistor Noise (`-0.038`) > LED Flux (`-0.032`) > Capacitance $C_{\text{th}}$ (`-0.015`) > Sensor Latency (`-0.0004`).

---

## 4. Verification Summary & Generated Artifact Paths

- **Test Execution:** `python -m pytest -v LUMOVITA_V3/tests` -> **`28 passed in 79.67s`** (`11` Phase 1 + `9` Phase 2A + `8` Phase 2B).
- **Models & Runners:** [thermal.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/thermal.py), [electrical.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/electrical.py), [thermal_controller.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/thermal_controller.py), [predictive_thermal.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/predictive_thermal.py), [integrated_optical_thermal.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/models/integrated_optical_thermal.py), [run_thermal_comparison.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/simulations/run_thermal_comparison.py), [run_thermal_faults.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/simulations/run_thermal_faults.py), [run_thermal_uncertainty.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/simulations/run_thermal_uncertainty.py).
- **Tests:** [test_predictive_thermal.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/tests/test_predictive_thermal.py), [test_integrated_optical_thermal.py](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/tests/test_integrated_optical_thermal.py).
- **300 DPI Figures (`results/figures/`):** `fig14_thermal_control_architecture.png` through `fig24_completion_temp_energy_tradeoff.png`.
