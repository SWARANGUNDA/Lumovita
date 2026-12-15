# LUMOVITA V3.0 — Phase 2B Limitations and Uncertainties

**Classification Notice:** All Phase 2B simulations represent computational model outputs anchored to Phase 1 component parameters (`config/parameters.json`) and explicit engineering assumptions. Zero laboratory thermal chamber measurements, airflow anemometry, bench electrical load tests, or clinical trials have been performed.

---

## 1. Hypothetical Cooling & Thermal Model Assumptions
1. **Unverified Variable-Speed Fan Scaling Laws (Category E):**
   - PWM fan electrical draw assumes $P_{\text{fan}}(u) = P_{\text{fan,max}}\,u^{2.2}$ with minimum startup duty $u_{\min} = 0.25$ and constant TPS61023 efficiency $\eta_{\text{aux}} = 0.92$. Real small-frame 4010 brushless DC fans frequently exhibit non-cubic stall deadbands, tachometer nonlinearity, and PWM switching dissipation variations not captured here.
   - Forced-convection conductance interpolation uses $g(u) = g_{\text{passive}} + (g_{\text{active}} - g_{\text{passive}})\,u^{0.7}$. While strictly exact at the Phase 1 endpoints ($u=0$ passive and $u=1$ rated active airflow), intermediate PWM duties `[0.25, 0.99]` are engineering approximations requiring experimental anemometry / transient thermocouple identification.
2. **Heatsink Constraint vs. Patient Skin Surface (`41.0°C` Distinction):**
   - All temperature bounds ($T_{\text{hs}} \le 41.0^\circ\text{C}$, $T_j \le 85.0^\circ\text{C}$, $T_{\text{air}} \le 50.0^\circ\text{C}$) are internal engineering research constraints. **MCPCB/heatsink temperature is NOT treated as equivalent to outer skin-contacting enclosure surface temperature**, especially in non-contact working-distance mode ($z \ge 20\text{ mm}$). True IEC 60601-1 Clause 11.1 / ISO 13732-1 compliance can only be established via physical steady-state touch calorimetry on a molded chassis.
3. **Lumped 3-Node Spatial Uniformity Simplification:**
   - The differential model treats the 36-LED aluminum MCPCB as an isothermal node ($T_{\text{hs}}$) and LED junctions as one weighted thermal mass ($T_j$). Center-to-edge PCB lateral temperature gradients across a `40 × 40 mm` substrate and localized heating beneath central Red emitters vs peripheral emitters are neglected.

## 2. Predictive Controller & Robustness Limitations
1. **Unmodeled Steady-State Cooling Faults (`F4_restricted_vent_45pct_35C` Negative Finding):**
   - Because `PredictiveThermalController` evaluates its horizon rollout using nominal resistance/conductance parameters without an online adaptive disturbance estimator ($\Delta R$ / cooling-factor observer), severe unmodeled vent obstruction (`ventilation_factor = 0.45`) causes nominal MPC to underestimate heating slope initially and trigger safety pre-abort earlier than reactive full-scale threshold cooling (`2.48 J/cm²` vs reactive `3.65 J/cm²` under `45%` airflow obstruction). Incorporating an Extended Kalman Filter (EKF) or Moving Horizon Estimator (MHE) for online effective $R_{\text{hs,amb}}$ identification is identified as a high-priority future control upgrade.
2. **Lack of Online Optical Flux Calibration:**
   - Under simultaneous plant flux variance (`flux_scale != 1.0`) and thermistor uncertainty, even integrated optical-thermal control still exhibits residual incident fluence spread matching uncalibrated LED output tolerance (demonstrated in Step 0 plant-separation check: `0.012%` matched -> `-9.58%` with `-10%/-8%` flux mismatch).
3. **Zero-Order Hold Solver Cadence (`SLSQP_ZOH_HOLD`):**
   - To balance solver tractability across long sessions, SLSQP re-solves every `5` control ticks when observed temperature remains stably below `40.2°C` and at `1.0 s` ticks when approaching limits. Sub-second high-frequency thermal disturbances could cause slightly delayed response during the `5 s` window outside the critical margin.
4. **Physical Feasibility Ceiling at `T_amb >= 41.0°C`:**
   - Active forced convection strictly rejects heat toward ambient air ($T_{\text{amb}}$). Under $T_{\text{amb}} = 45.0^\circ\text{C}$ (exceeding Hyderabad's `43.9°C` 2024 peak), all five cooling strategies physically cannot hold $T_{\text{hs}} \le 41.0^\circ\text{C}$ and rightly terminate immediately (`INFEASIBLE_THERMAL_LIMIT`). No solid-state cooling (e.g., Peltier/TEC) is included in LUMOVITA hardware.

## 3. Step 0 Phase 2A Geometry Re-Evaluation Findings
- Re-examining the Phase 2A continuous Pareto optimum (`pitch = 9.814 mm, z = 20.0 mm`) revealed that minimizing combined Mode 1 (`660+850 nm`) spatial CV% alone (`2.34%`) introduced large **individual wavelength non-uniformity** (`Red CV = 15.95%, min/max = 0.551`; `NIR CV = 19.44%, min/max = 0.367`) because perimeter Red emitters concentrated near boundaries while interior NIR emitters peaked centrally at `z = 20 mm`.
- Maintaining a `checkerboard` arrangement preserves equal wavelength-specific spatial uniformity (`CV = 7.95%` at nominal `(8 mm, 50 mm)` and `8.14%` at `(9.814 mm, 20 mm)` across Red, NIR, and Blue independently).

## 4. Monte Carlo Distribution Assumptions
- All 7 stochastic parameters (`r_th_rel_std = 20%`, `c_th_rel_std = 15%`, `fan_eff ∈ [0.60, 1.15]`, `t_amb_std = 4.0°C`, `phi_e_rel_std = 8%`, `sensor_noise ∈ [0.1, 0.8]°C`, `latency ∈ [0, 6] s`) are Category E engineering estimates selected to bracket realistic field spread; they do not represent empirical lot measurements.

---
*Status: Verification & numerical robustness complete; hardware thermal imaging and thermocouple bench characterization remain required before hardware claims.*
