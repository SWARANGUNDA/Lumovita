# LUMOVITA: A Computational Multiphysics Framework for Adaptive Optical Dosimetry, Thermal Management and Energy Optimization of Solar-Powered Multi-Wavelength LED Systems

**Gunda Swaran$^{1,*}$**  
$^1$ Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, Telangana, India  
$^*$ Corresponding Author: Gunda Swaran (Email: swarangunda023@gmail.com)

**Manuscript Classification:** Original Computational Engineering Research (Simulation-Only Study; Zero Clinical or Biological Validation Claimed)

---

## 1. Abstract

**Background and Purpose:** Commercial multi-wavelength photobiomodulation (PBM) and antimicrobial blue-light arrays remain expensive and dependent on continuous grid power, constraining research deployment in off-grid settings. While open-loop LED instruments have been proposed, uncompensated changes in working distance, LED thermal flux droop, enclosure heating, battery voltage droop, and intermittent solar irradiance degrade delivered incident fluence accuracy and hardware reliability. This work presents **LUMOVITA V3.0**, an open, reproducible, purely computational multiphysics engineering framework and virtual research laboratory that coordinates finite-array optical dosimetry, predictive two-tier thermal management, and energy-aware solar-battery scheduling.

**Methods:** All subsystem models—1S2P `INR18650-25R` Li-ion storage (`18.00 Wh` nominal / `14.40 Wh` usable above `20%` SoC reserve), `TPS61165` constant-current boost conversion (`350.88 mA` hardware ceiling, `0.96 A` minimum guaranteed switch current limit), auxiliary `5.0 V` `TPS61023` fan boost conversion, `36`-emitter commercial `ams OSRAM` LED arrays (`660 nm` `GH CSSPM1.24`, `850 nm` `SFH 4710`, `451 nm` `GD CSSPM1.14`), a coupled 3-node thermal ODE network ($T_j$, $T_{\text{hs}}$, $T_{\text{air}}$), and `CN3791` MPPT solar harvesting evaluated over full-year `2024` NASA POWER Hyderabad hourly irradiance (`8,784 h`)—are parameterized from a centralized configuration file. SciPy multi-objective optimization minimizes combined and wavelength-specific spatial non-uniformity (`CV%`) alongside battery energy per `4.0 J/cm²` research incident fluence target. A closed-loop distance-adaptive exposure controller (`brentq` PWM dimming + trapezoidal integration) is integrated with a causal receding-horizon predictive thermal solver (`SciPy SLSQP`, `H_p = 20 s` + deterministic fallback shield) and tested against separated perturbed plants with thermistor noise, sensor latency, fan faults, and `N = 500–1,000` Monte Carlo trials.

**Results:** Re-auditing unbuilt V2.0 baselines eliminated power double-counting (`2.39 W` KVL-verified boost load at `6.60 V`) and separated incident air fluence (`5.87 mW/cm²` nominal Mode 1, `9.17 mW/cm²` Mode 2 Blue at `50 mm`) from absorbed biological dose. Requiring balanced wavelength-specific homogeneity resolves single-channel hotspots induced by `20 mm` combined optimization (`Red CV 15.95%`, `NIR CV 19.44%`), achieving symmetric **`3.07%` worst-channel CV** at `(pitch = 13.25 mm, z = 20.0 mm)`. Under simultaneous hot ambient (`35°C`), sensor delay (`3 s`), thermistor noise (`0.4°C`), and a `+30 mm` working-distance disturbance, the integrated optical-thermal-energy architecture achieves **`-0.004%` incident fluence error** (`4.000 J/cm²`), respects the `41.0°C` research heatsink limit (`38.56°C` peak), and consumes **`0.602 Wh`**—`50.8%` less energy than non-thermal distance-adaptive constant-fan operation at nominal geometry (`1.224 Wh`). Across `8,784 h` of Hyderabad 2024 weather at `16` exposures/day, energy-aware adaptive scheduling completes `5,828` exposures with zero brownouts and zero thermal aborts versus `14` energy deficits and `146` thermal aborts under fixed scheduling.

**Conclusions:** Coupled computational optimization substantially reduces modeled optical fluence errors and energy waste compared with fixed open-loop timers while identifying physical failure boundaries (`T_amb >= 41°C`, unmodeled vent obstruction `F4`, and uncalibrated LED flux drift without photodiode feedback). These results establish an open, fully reproducible software blueprint and interactive virtual prototype strictly awaiting future laboratory bench and goniometric validation.

---

## 2. Keywords
Photobiomodulation instrumentation; adaptive optical dosimetry; finite LED array optimization; model predictive thermal control; off-grid solar medical engineering; multiphysics simulation; uncertainty quantification.

---

## 3. Introduction

Photobiomodulation (PBM) at red (`660 nm`) and near-infrared (`850 nm`) wavelengths and antimicrobial photoinactivation near blue (`451 nm`) bands have been widely investigated across cellular bioenergetics, wound care, and dermatological instrumentation [R04, R06, R07, R09, R12]. Despite clinical interest [R02], translating multi-wavelength LED arrays into reliable off-grid instrumentation presents severe electro-optical, thermal, and power autonomy challenges [R01, R03, LR01, LR02]. Most portable demonstrators operate strictly open-loop using fixed exposure timers and fixed fan speeds, implicitly assuming constant target distance, invariant LED forward voltage and radiant efficiency, unlimited ambient heat rejection, and uninterrupted power supply.

Project LUMOVITA evolved across three strictly delineated stages: **LUMOVITA V1.0 (2025)** was physically assembled as an elementary low-cost LED illumination demonstrator (`TP4056`, `LM317`, manual DPDT switching, internal temporary wiring adjustments) strictly for qualitative bench demonstration and held zero quantitative medical validation; **LUMOVITA V2.0 (2026)** formulated a conceptual solar-buffered 1S2P boost redesign that underwent an independent scientific audit uncovering electrical power-balance errors, missing fan boost voltage regulation, equal-flux optical assumptions, synthetic solar curves, and citation discrepancies; finally, **LUMOVITA V3.0 (present work)** replaces every flawed assumption with an open, audited, parameter-traceable computational multiphysics platform integrating adaptive optical dosimetry, two-tier predictive thermal management, annual NASA POWER solar scheduling, Monte Carlo uncertainty propagation, and an interactive HTML5 virtual laboratory. Neither V2.0 nor V3.0 has been physically manufactured or biologically tested; all outputs are computational predictions of incident radiant exposure in air.

---

## 4. Literature Review

Three primary bodies of prior engineering literature govern portable solar-buffered multi-wavelength LED systems:
1. **Solar-Powered Off-Grid Phototherapy & Portable LED Devices:** Solar-buffered LED medical phototherapy has been field-tested cleanly in low-resource neonatal bilirubin care [LR01, LR02], alongside wearable battery-driven `830 nm` PBM patches [LR03]. These studies prove solar-powered LED therapeutics are practically viable while highlighting power-budgeting and overheating vulnerabilities in warm climates.
2. **LED Optical Array Modeling & Uniformity Calibration:** Analytical design rules for square/circular Lambertian LED arrays were established by Moreno et al. [LR06], extended through computer-vision PWM uniformity calibration [LR04] and multipanel radiometric/spectral mapping frameworks [LR07]. Biphasic incident fluence reporting guidelines explicitly mandate separate reporting of wavelength, irradiance (`mW/cm²`), duration, spatial distribution, and exposure (`J/cm²`) [R14, R19]. However, clinical reviews report persistent inter-study dosimetric inconsistency [LR05].
3. **Thermal Constraints & Off-Grid Scheduling:** Medical equipment surface benchmarks [R15, R20] bound accessible surface temperatures near `41–43°C` for prolonged exposure, while semiconductor `T_j` thermal droop lowers optical efficiency during heating. Prior LED optimization literature frequently tunes steady-state array geometry or static PWM brightness in isolation from TPS61165 switch-current limits (`I_LIM = 0.96 A`), enclosure heat trapping, thermistor latency, and intermittent PV diurnal curtailment.

---

## 5. Research Gap

Existing prior art addresses solar battery sizing, Lambertian array spacing, or steady-state heatsink estimation separately rather than as one coupled closed-loop dynamic system. Specifically, three practical gaps motivate this computational study:
1. Optimizing combined dual-wavelength `(Red + NIR)` irradiance uniformity without enforcing single-wavelength fairness can produce deceptively flat total profiles that conceal severe per-wavelength center/edge hotspots (`> 15% CV`) when LED packages differ in radiant output (`660 nm` vs `850 nm`).
2. Open-loop exposure timers fail under handheld distance variations (`20–150 mm`), LED thermal droop, and battery voltage sag below boost switch-current derating thresholds (`< 3.28 V`).
3. Fixed active fan operation unnecessarily drains off-grid `18 Wh` battery reserves during cool morning clinics (`20–25°C`), while uncoordinated reactive or nominal MPC schemes require systematic comparison against realistic sensor latency, noise, fan faults, and unmodeled ventilation obstructions.

---

## 6. Research Objectives

1. Construct a strictly verified, energy-conserving electro-opto-thermo-solar multiphysics foundation (`LUMOVITA_V3`) driven exclusively by a single centralized parameter configuration ([parameters.json](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/config/parameters.json)).
2. Formulate and compare 5 LED matrix arrangements (`striped`, `checkerboard`, `concentric`, `symmetric_wavelength`, discrete `optimized`) plus wavelength-fair SciPy multi-objective Pareto optimization across spacing (`4.5–16.0 mm`) and working distance (`20–150 mm`).
3. Develop a distance-adaptive optical dosimetry controller coupled with causal receding-horizon predictive thermal management (`SLSQP` + deterministic fallback shield) operating strictly within verified hardware constraints (`I_peak <= 0.96 A`, `T_hs <= 41.0°C`, `T_j <= 85.0°C`, `SoC >= 20%`).
4. Quantify real-world controller robustness against separated perturbed plants, fault modes (fan stall, `50%` degradation, `55%` restricted ventilation, optimizer faults), and NASA POWER `2024` annual weather (`8,784 h`).
5. Deliver an interactive data-driven HTML virtual research laboratory and complete open-source verification suite.

---

## 7. System Architecture

LUMOVITA V3.0 (Design A) comprises five coupled physical subsystems and two software control loops (Figure 14):
- **Solar Harvester:** `5.0 W` polycrystalline PV module (`V_mp = 9.0 V`, `V_oc = 10.8 V`) driving a Consonance `CN3791` buck MPPT Li-ion charger (`V_reg = 4.20 V`, assumed stage efficiency `η = 0.90`).
- **Energy Storage & PCM:** 1S2P Samsung `INR18650-25R` pack (`3.60 V` nominal, `5000 mAh`, `18.00 Wh` total, `14.40 Wh` usable over `[3.00, 4.20] V` / `80%` DoD) protected by `DW01A + 2×FS8205A` (`R_total,pack = 25.08 mΩ`).
- **Optical Load & Boost Regulation:** TI `TPS61165` constant-current boost (`f_sw = 1.2 MHz`, `R_sense = 0.57 Ω`, max ceiling `350.88 mA`, `I_LIM,min = 0.96 A`). **Mode 1** configures `12` parallel `3S` strings (`6× Red 660 nm` + `6× NIR 850 nm` = `36` LEDs at `6.60 V`, `29.24 mA/string`). **Mode 2** configures `18` parallel `2S` `451 nm` Blue strings (`36` LEDs at `6.20 V`, `19.49 mA/string`).
- **Thermal Actuation:** Shared `60 g` aluminum MCPCB/heatsink (`C_hs = 54 J/K`) cooled by a `5.0 V / 120 mA` `4010` fan powered from a dedicated `TPS61023` auxiliary boost rail (`η = 0.92`, eliminating direct `3.6 V` battery fan undervoltage present in conceptual V2.0).
- **Coupled Control Layer:** Phase 2A optical distance loop supplies desired setpoint `I_des(z_meas)` and integrates live trapezoidal fluence `H(t)`; Phase 2B `PredictiveThermalController` optimizes `(I_cmd, u_fan)` from causal delayed/noisy `(T_j, T_hs, T_air)` observations over horizon `H_p = 20 s`.

---

## 8. Mathematical Modelling

### 8.1 Boost Converter, LED Electro-Optical Scaling & TPS61165 Current Ceiling
Forward voltage scales logarithmically with branch current $I_b$ and linearly with junction temperature $T_j$:
$$V_f(I_b, T_j) = V_{f,\text{ref}} + n V_T \ln\left(\frac{I_b}{I_{\text{ref}}}\right) + R_s(I_b - I_{\text{ref}}) + \frac{\partial V_f}{\partial T}(T_j - 25)$$
Radiant flux $\Phi_e = P_{\text{elec}}\,\eta_{\text{WPE}}(I_b, T_j)$ incorporates low-current WPE scaling and linear thermal roll-off (`0.0045`, `0.0040`, `0.0020 /°C` for Red, NIR, Blue), preserving strict conservation $\Phi_e < P_{\text{elec}}$. At boost input $V_{\text{batt}}$ and rail $V_{\text{rail}}$, peak switch current $I_{\text{peak}} = I_{\text{out}}/(1-D) + \frac{1}{2}\Delta I_L$ restricts allowable $I_{\text{out}}$ to $I_{\text{peak}} \le 0.96\text{ A}$ (derating smoothly from `350.9 mA` down to `299.6 mA` @ `3.00 V` in Mode 1).

### 8.2 Full Finite-Array Lambertian Superposition
Across pixel coordinates $(X, Y)$ inside the standardized `40 × 40 mm` central wound target mask at distance $z$:
$$E_\lambda(X,Y,z) = 1000 \sum_{i \in \mathcal{S}_\lambda} \Phi_{e,\lambda}(I_i, T_j)\,\frac{m_\lambda + 1}{2\pi r_{i,\text{cm}}^2}\left(\frac{z}{r_i}\right)^{m_\lambda} \quad [\text{mW/cm}^2]$$
with $r_i = \sqrt{(X-x_i)^2 + (Y-y_i)^2 + z^2}$ and $m_\lambda = 1.0$ (`120°` FWHM). Numerical grid independence was verified across `N ∈ {41, 81, 121, 241}`.

### 8.3 Dynamic Variable-Cooling 3-Node Thermal ODEs
$$\begin{aligned}
C_j \frac{dT_j}{dt} &= P_{\text{th,led}} - \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}} \\
C_{\text{hs}} \frac{dT_{\text{hs}}}{dt} &= \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}} - g_{\text{hs}}(u_{\text{eff}})(T_{\text{hs}} - T_{\text{amb}}) - g_{\text{he}}(u_{\text{eff}})(T_{\text{hs}} - T_{\text{air}}) \\
C_{\text{air}} \frac{dT_{\text{air}}}{dt} &= P_{\text{encl}}(u_{\text{fan}}) + g_{\text{he}}(u_{\text{eff}})(T_{\text{hs}} - T_{\text{air}}) - g_{\text{aa}}(u_{\text{eff}})(T_{\text{air}} - T_{\text{amb}})
\end{aligned}$$
where $g_x(u_{\text{eff}}) = [g_{x,\text{passive}} + (g_{x,\text{active}} - g_{x,\text{passive}})u_{\text{eff}}^{0.7}]\,\gamma_{\text{vent}}$ and enclosure dissipation $P_{\text{encl}}$ sums TPS61165 switch/diode/quiescent loss, string ballast resistor loss, sense resistor loss, and TPS61023 fan converter loss. Integrated via sub-stepped RK4 (`10` substeps/tick).

### 8.4 Solar PV NOCT Model & Battery Energy Conservation
Using hourly irradiance $G$ and $2\text{ m}$ ambient $T_{\text{amb}}$ (`NASA POWER 2024 Hyderabad`, `17.385°N, 78.487°E`), cell temperature $T_{\text{cell}} = T_{\text{amb}} + G(45-20)/800$ yields MPPT battery charging input after `-0.4%/°C` silicon derating and `η_CN3791 = 0.90`. Every hourly step satisfies $\Delta E_{\text{batt}} = E_{\text{in}} - E_{\text{curtail}} - E_{\text{chg,loss}} - E_{\text{self-dis}} - E_{\text{load}}$.

---

## 9. Adaptive Control Algorithms

1. **Distance-Adaptive Optical Dosimetry (`models/adaptive_dosimetry.py`):** Reads noisy range `z_meas` clipped to `[20, 150] mm`, uses SciPy `brentq` when `z < z_nom` to dim current downward within `[70.2 mA, I_allow(V_batt)]` matching nominal `E_ref`, integrates separate wavelength fluences ($H_{660}, H_{850}, H_{451}$) by trapezoidal quadrature, and enforces `I_peak <= 0.96 A`, `SoC`, and timeout bounds.
2. **Two-Tier Receding-Horizon Predictive Thermal Control (`models/predictive_thermal.py`):** Evaluates a `20 s` causal scalar RK2 rollout from delayed noisy observations `(t_j_obs, t_hs_obs, t_air_obs)` and minimizes weighted optical error (`w = 40.0`), fan power (`w = 1.2`), soft fan onset above `38.2°C` (`w = 18.0`), and hard current-dimming barrier above `40.4°C` (`w = 600.0`) via warm-started `SciPy SLSQP` with exact KKT zero-cost short-circuiting and automatic deterministic grid fallback (`_fallback_grid_control`).
3. **Energy-Aware Solar Scheduler (`models/adaptive_solar.py`):** Applies ambient thermal feasibility gating (`T_amb < 39.5°C`), same-day deferral of hot afternoon sessions, priority protection below `SoC = 28%` preserving `20%` reserve, and dual-slot surplus dispatch above `SoC = 85%`.

---

## 10. Optimization Methodology

1. **Five-Arrangement Discrete Optimization:** Compared `striped`, `checkerboard`, `concentric`, `symmetric_wavelength`, and seeded pairwise-swap `optimized` placements at nominal `(pitch = 8.0 mm, z = 50.0 mm)`.
2. **Multi-Objective Wavelength-Fair Geometry Optimization:** After Step 0 revealed per-channel `CV` inflation at `20 mm` perimeter-Red configurations, joint `SciPy L-BFGS-B` optimization minimized $J(w) = w\,(\max(\text{CV}_{M1}, \text{CV}_R, \text{CV}_N)/7.95) + (1-w)\,(E_{4J}/0.630)$ over `pitch ∈ [4.5, 16.0] mm` and `z ∈ [20, 150] mm` on balanced checkerboard arrays.

---

## 11. Computational Experimental Setup

All solvers ran deterministically (`seed = 20261215`) in Python 3.12 (`NumPy 2.2.1`, `SciPy 1.17.0`, `Pandas 2.2.3`, `Matplotlib 3.10.3`). Four primary computational campaigns were executed:
1. Optical sweep & arrangement comparison (`20–150 mm` distance, `4.5–16 mm` pitch, `1,000`-sample optical MC).
2. Fixed vs. adaptive optical controller stress testing across `10` disturbance/fault scenarios (`S1–S10`).
3. Five-strategy thermal management evaluation across `20–45°C` ambients, `60 min` continuous soak, `3×` repeated cycles, separated `+20% R_th / -15% C_th / -8% flux / 3 s lag` plant mismatch, `6` fault stressors (`F1–F6`), prediction horizons `H_p ∈ [5..60] s`, and `N = 500` paired perturbed-plant Monte Carlo runs.
4. Full-year `2024` Hyderabad solar scheduling (`8,784 h`, `12` and `16` exposures/day) + `4`-architecture integrated comparison.

---

## 12. Results and Discussion

### 12.1 Phase 1 Baseline & Phase 2A Optical Optimization
At nominal `(8.0 mm, 50.0 mm, 350.88 mA, 25°C)`, Mode 1 achieves `5.871 mW/cm²` (`4.218 Red + 1.653 NIR`, `7.950% CV`, `min/max = 0.688`), requiring `11.35 min` (`0.637 Wh`) for `4.0 J/cm²`; Mode 2 Blue delivers `9.173 mW/cm²` (`7.94% CV`, `7.27 min`). Discrete wavelength-slot swap reduced combined Mode 1 CV `-11.10%` down to `7.068%` (outer Red / inner NIR), whereas unconstrained continuous `(9.814 mm, 20.0 mm)` reached `2.343%` combined CV only by creating `15.95%` Red and `19.44%` NIR single-channel non-uniformity. Enforcing wavelength-fairness via balanced checkerboard optimization (`w = 0.50`) yields **`(pitch = 13.25 mm, z = 20.0 mm)` with `3.070%` worst-channel CV** across ALL bands simultaneously (`8.56 mW/cm²`, `0.437 Wh/session`).

### 12.2 Integrated 4-Architecture Evolution Under Simultaneous Stress

| Architecture | Geom `(p, z)` | Worst Ch CV% | Peak $T_{\text{hs}}$ (°C) | Fluence Error (%) | Battery Energy (Wh) | Outcome |
|---|---|---:|---:|---:|---:|---|
| 1. Original Baseline (Const Fan, Fixed) | `(8.0, 50.0)` | 7.95 | 36.70 | -42.27 | 0.630 | Fixed Timer Expired |
| 2. Optical-Optimized (Fair Geom, Fixed) | `(13.25, 20.0)` | 3.07 | 36.69 | -34.14 | 0.433 | Fixed Timer Expired |
| 3. Adaptive Optical (Const Fan, 8/50) | `(8.0, 50.0)` | 7.95 | 36.70 | +0.02 | 1.224 | Target Fluence Reached |
| 4. Integrated Opt-Thermal-Energy (Fair Geom) | `(13.25, 20.0)` | **3.07** | **38.56** | **-0.004** | **0.602** | **Target Fluence Reached** |

Under simultaneous `35°C` hot ambient + `+30 mm` step disturbance, Architecture 4 eliminates open-loop under-exposure (`-42.27% -> -0.004%`), improves worst-channel spatial homogeneity (`7.95% -> 3.07%` CV), respects `41.0°C`, and cuts session battery demand **`50.8%` vs Adaptive Optical with constant cooling (`0.602 Wh` vs `1.224 Wh`)**.

### 12.3 Negative & Infeasible Thermal/Optical Findings
- **Unobserved LED Optical Drift (`S6`, `S_plant_mismatch`):** Distance/thermal control without a monitor photodiode cannot observe a `-15%` LED flux bin deficit (`-14.89%` error remaining in `S6`).
- **Extreme Ambients (`45°C`):** Ambient above the `41.0°C` constraint renders forced-air cooling physically impossible; all strategies abort safely (`INFEASIBLE_THERMAL_LIMIT`).
- **Severe Ventilation Blockage (`F4`, `45%` airflow):** Non-adaptive nominal MPC triggers conservative safety abort earlier (`40.65°C`, `2.48 J/cm²`) than full-gain threshold cooling (`38.79°C`, `3.65 J/cm²`), identifying online thermal resistance estimation (`EKF/MHE`) as a concrete future improvement.

### 12.4 Annual Solar & Battery Scheduling (`2024` Hyderabad NASA POWER)
Across `8,784 h` (`19.75 Wh/day` nominal uncurtailed average harvest), fixed clinic scheduling (`16` sessions/day, `0.630 Wh/session` constant fan) suffers `146` afternoon thermal aborts during hot pre-monsoon days and `14` energy-deficit brownouts (`min SoC = 20.0%`, `5,696` completed), whereas adaptive scheduling achieves **`5,828` completed exposures (`+132`) with zero energy brownouts and zero thermal aborts (`min SoC = 24.83%`)**, while raising May `ClearPeakDay` (`2024-05-03`) completion from `5/12` to `10/12`.

---

## 13. Baseline Comparisons & Virtual Prototype

All comparative figures (`fig1–fig27`) are generated reproducibly directly from exported CSVs, and compiled into [lumovita_virtual_lab.html](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/virtual_lab/lumovita_virtual_lab.html) embedding actual `parameters.json` coefficients, live `60×60 mm` finite-array heatmap Canvas computation, live `20 min` 3-node thermal ODE integration, interactive SVG hardware bus visualization, CSV export, and real Phase 1–3 research dashboard datasets.

---

## 14. Uncertainty Analysis (`N = 500–1,000`, Assumed Distributions)

Using strictly assumed (Category E) tolerance spreads:
- **Optical Irradiance (`N = 1000`, `z = 50±3 mm`, `T_j = 45°C`):** `5.370 ± 0.598 mW/cm²` (`5th–95th PI: [4.432, 6.395]`), requiring `12.57 ± 1.39 min` for `4.0 J/cm²`, dominated by distance (`r = -0.775`) and Red flux (`r = +0.544`).
- **Thermal Robustness (`N = 500` Perturbed Plants):** Integrated control removes reactive's `-4.02%` thermal droop bias (`+0.09 ± 8.39%` vs `-4.02 ± 8.44%`), lowers fan energy `83.5%` (`0.00107` vs `0.00649 Wh`), and maintains `0.000°C` overshoot (`99.2%` vs `99.6%` feasible), driven predominantly by ambient temperature (`r = +0.953`).
- **Solar-Battery Autonomy (`N = 1000`, `±12%` PV scatter, `±4%` pack capacity):** Battery usable reserve averages `14.39 ± 0.58 Wh`, supporting `20.67 ± 2.43` exposures per full charge and yielding `EAR = 2.36 ± 0.38` (`5th–95th PI: [1.77, 3.06]`) at `12` exposures/day.

---

## 15. Limitations

1. **Purely Computational Study:** Zero bench radiometry, thermal imaging, biological assays, or clinical trials have been conducted on Design A / V3.0.
2. **Incident Air Exposure Only:** Subsurface skin absorption, reflection, scattering, and blood perfusion (MCML/Pennes bioheat) are not modeled.
3. **Unverified Component Assumptions:** Fan scaling exponents (`2.2`, `0.7`), lumped thermal capacitances, and Monte Carlo spreads are engineering estimates requiring physical characterization.
4. **Telemetry & Feedback Gaps:** An inline photodiode calibration channel is absent (`S6` `-15%` flux error), and nominal MPC lacks online $R_{\text{th}}$ identification (`F4` vent obstruction vulnerability).

---

## 16. Conclusion

LUMOVITA V3.0 demonstrates a reproducible, energy-conserving computational blueprint linking LED optics, boost current limits, predictive thermal regulation, and meteorological solar scheduling. Coordinating wavelength-fair array geometry, distance-adaptive exposure timing, and two-tier predictive fan control substantially reduces modeled exposure errors (`-42.3%` -> `-0.004%`) and battery draw (`-50.8%` under hot step disturbance) compared with open-loop active baselines while transparently identifying operational physical boundaries.

---

## 17. Future Work

1. Physical bench fabrication and verification of `TPS61165` thermal efficiency, integrating sphere radiometry (`660/850/451 nm`), and MCPCB thermocouple time-constant identification.
2. Addition of an onboard reference photodiode and Extended Kalman Filter (EKF) online thermal resistance estimator to resolve unmodeled LED binning drift (`S6`) and vent obstruction (`F4`).
3. Monte Carlo photon transport (`MCML`) subsurface dosimetry coupling before any pre-clinical biological testing.

---

## 18. Data and Code Availability

All Python solvers, verification tests, NASA POWER `2024` input JSON (`nasa_power_hyderabad_hourly_2024.json`), CSV outputs (`LUMOVITA_V3/reports/`, `LUMOVITA_V3/results/csv/`), 300 DPI figures, and virtual lab files reside openly under `LUMOVITA_V3/` and execute reproducibly under `seed = 20261215`.

---

## 19. Verified References

- **[R01]** World Health Organization (2021). *WHO compendium of innovative health technologies for low-resource settings 2021: COVID-19 and other health priorities*. ISBN `978-92-4-003250-7`.
- **[R02]** Sen C. K. (2021). Human Wound and Its Burden: Updated 2020 Compendium of Estimates. *Advances in Wound Care*, 10(5), 281–292. DOI: `10.1089/wound.2021.0026`.
- **[R03]** Alkire B. C. et al. (2015). Global access to surgical care: a modelling study. *The Lancet Global Health*, 3(6), e316–e323. DOI: `10.1016/S2214-109X(15)00115-4`.
- **[R04]** Hamblin M. R. (2016). Photobiomodulation or low-level laser therapy. *Journal of Biophotonics*, 9(11–12), 1122–1124. DOI: `10.1002/jbio.201670113`.
- **[R05]** de Freitas L. F.; Hamblin M. R. (2016). Proposed Mechanisms of Photobiomodulation or Low-Level Light Therapy. *IEEE Journal of Selected Topics in Quantum Electronics*, 22(3), 7000417. DOI: `10.1109/JSTQE.2016.2561201`.
- **[R06]** Karu T. I. (2010). Multiple roles of cytochrome c oxidase in mammalian cells under action of red and IR-A radiation. *IUBMB Life*, 62(8), 607–610. DOI: `10.1002/iub.359`.
- **[R07]** Chung H. et al. (2012). The Nuts and Bolts of Low-Level Laser (Light) Therapy. *Annals of Biomedical Engineering*, 40(2), 516–533. DOI: `10.1007/s10439-011-0454-7`.
- **[R08_NEW]** Ferraresi C. et al. (2015). Low-level laser (light) therapy increases mitochondrial membrane potential and ATP synthesis in C2C12 myotubes with a peak response at 3–6 h. *Photochemistry and Photobiology*, 91(2), 411–416. DOI: `10.1111/php.12379`.
- **[R09]** Dai T. et al. (2012). Blue light for infectious diseases: *Propionibacterium acnes*, *Helicobacter pylori*, and beyond? *Drug Resistance Updates*, 15(4), 223–236. DOI: `10.1016/j.drup.2012.07.001`.
- **[R10]** Wang Y. et al. (2017). Antimicrobial blue light inactivation of pathogenic microbes: State of the art. *Drug Resistance Updates*, 33–35, 1–22. DOI: `10.1016/j.drup.2017.10.002`.
- **[R11]** Whelan H. T. et al. (2001). NASA light emitting diode medical applications from deep space to deep sea. *AIP Conference Proceedings*, 552, 35–45. DOI: `10.1063/1.1357902`.
- **[R12]** Barolet D. (2008). Light-emitting diodes (LEDs) in dermatology. *Seminars in Cutaneous Medicine and Surgery*, 27(4), 227–238. DOI: `10.1016/j.sder.2008.08.003`.
- **[R14]** Jenkins P. A.; Carroll J. D. (2011). How to report low-level laser therapy (LLLT)/photomedicine dose and beam parameters in clinical and laboratory studies. *Photomedicine and Laser Surgery*, 29(12), 785–787. DOI: `10.1089/pho.2011.9895`.
- **[R15]** ISO (2006). *ISO 13732-1:2006 Ergonomics of the thermal environment — Hot surfaces*.
- **[R19]** Huang Y.-Y.; Chen A. C.-H.; Carroll J. D.; Hamblin M. R. (2009). Biphasic Dose Response in Low Level Light Therapy. *Dose-Response*, 7(4), 358–383. DOI: `10.2203/dose-response.09-027.Hamblin`.
- **[R20]** IEC (2012). *IEC 60601-1:2005+AMD1:2012 Medical electrical equipment — Part 1: General requirements for basic safety and essential performance*.
- **[LR01]** Amadi H. O. et al. (2026). Solar-powered phototherapy for severe neonatal hyperbilirubinemia in low-resource settings: a multicentre implementation study in Nigeria. *Frontiers in Pediatrics*, 1967434. DOI: `10.3389/fped.2026.1967434`.
- **[LR02]** BMJ Innovations Study Team (2024). A solar-powered device for the treatment of neonatal hyperbilirubinaemia in hard-to-reach settings tested in Nigeria. *BMJ Innovations*, 001286. DOI: `10.1136/bmjinnov-2024-001286`.
- **[LR03]** Rujitanaroj P. et al. (2026). Development and technical validation of a portable photobiomodulation patch incorporating 830 nm light-emitting diodes for postoperative scar management. *Scientific Reports*, 16. DOI: `10.1038/s41598-026-65904-8`.
- **[LR04]** Wang X.; Xiong J.; Hu X.; Li Q. (2022). Implementation and uniformity calibration of LED array for photodynamic therapy. *Journal of Innovative Optical Health Sciences*, 2240004. DOI: `10.1142/S1793545822400041`.
- **[LR05]** Miranda M. B. et al. (2026). Clinical dosimetry and efficacy of LED photobiomodulation for chronic lower-limb wound healing: a systematic review of randomized trials. *Lasers in Medical Science*. DOI: `10.1007/s10103-026-04928-y`.
- **[LR06]** Moreno I.; Avendaño-Alejo M.; Tzonchev R. I. (2006). Designing light-emitting diode arrays for uniform near-field irradiance. *Applied Optics*, 45(10), 2265–2272. DOI: `10.1364/AO.45.002265`.
- **[LR07]** Gerelli E.; Wagnières G.; Joniová J. (2026). Radiometric and spectral characterization of multipanel planar light-emitting devices: a generalizable irradiance mapping approach for dose estimation. *Journal of Biomedical Optics*, 31(5), 055001. DOI: `10.1117/1.JBO.31.5.055001`.
