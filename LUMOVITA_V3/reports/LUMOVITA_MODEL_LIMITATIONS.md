# LUMOVITA V3.0 — Model Assumptions, Boundaries, and Limitations

This document transparently catalogs all modeling assumptions, unverified inputs, and physical boundaries of the **LUMOVITA V3.0 Phase 1** computational platform.

---

## 1. General Epistemological Boundary
* **Purely Computational Platform:** V3.0 has **not** been physically manufactured, bench-tested, or biologically/clinically evaluated. All outputs are **Class B (datasheet)**, **Class C (analytical calculation)**, or **Class D/E (numerical simulation / engineering assumption)**—never **Class A (physical measurement)**.
* **No Clinical Efficacy Claims:** Computed incident surface irradiance ($\text{mW/cm}^2$) and exposure durations for $4.0\text{–}10.0\text{ J/cm}^2$ describe **incident radiant exposure on a flat geometric plane in air**, NOT absorbed photon fluence in living tissue and NOT therapeutic healing efficacy.

---

## 2. Electrical Model Limitations
1. **No Time-Domain SPICE Transient Solver:** Because `ngspice`/`LTspice` is not part of this environment, `models/electrical.py` uses an explicitly derived steady-state physics-based switching-loss analytical model (`P_cond + P_ind + P_diode + P_sw + P_q`) rather than cycle-by-cycle PWM transient simulation. Startup inrush, loop phase margin, and load-step overshoot are **not modeled** (`UNVERIFIED`).
2. **LED Low-Current $V_f$ and $\text{WPE}$ Scaling:** Commercial LED datasheets (`GH CSSPM1.24`, `SFH 4710`, `GD CSSPM1.14`) specify parameters at $350\text{–}500\text{ mA}$ pulsed test currents, whereas Design A operates branches at $19.5\text{–}29.2\text{ mA}$ DC. Shockley logarithmic scaling ($n=2.0$, $R_s$) and low-current WPE scaling factors (`0.80–0.85`) are **Class E engineering estimates** requiring curve-tracer and integrating-sphere verification.
3. **Passive Ballast Current Imbalance:** Mode 1 (`6 Red + 6 NIR` 3S branches) and Mode 2 (`18 Blue` 2S branches) share a single TPS61165 sense loop. Manufacturing $V_f$ binning tolerances ($\pm 5\%$) and temperature-induced $-dV_f/dT$ shifts cause branch-to-branch current skew (quantified analytically in Design A; full statistical distribution deferred to Phase 2 Monte Carlo).
4. **Simultaneous Charge & Load:** `CN3791` lacks an integrated power-path selector. Baseline simulations assume therapy sessions draw from the battery independently of charge-termination sensing, or require adding an external ideal-diode/MOSFET power-path circuit before hardware fabrication.

---

## 3. Optical Model Limitations
1. **Ideal Planar Lambertian Geometry:** Emitters are modeled as ideal point-like $120^\circ$ Lambertian sources ($m = 1.0$) in air. Silicone lens refraction at wide angles, die shadow, MCPCB reflectance, and enclosure aperture vignetting are omitted.
2. **Incident Surface Irradiance vs. Absorbed Tissue Dose:** Real human skin reflects $\sim 20\text{–}40\%$ of incident photons (Fresnel + diffuse backscattering depending on melanin index and wound exudate) and exhibits wavelength-dependent Monte Carlo scattering/absorption. Tissue dosimetry is not modeled in Phase 1.
3. **Nominal $T_j = 25^\circ\text{C}$ Baseline Decoupling:** Baseline optical maps evaluate $\Phi_e$ at $T_j = 25^\circ\text{C}$ (full coupled electro-optical-thermal iteration is deferred to Phase 2). At $T_j \approx 30\text{–}42^\circ\text{C}$ (active cooling), Red/NIR thermal droop is $\sim 2\text{–}8\%$.

---

## 4. Thermal Model Limitations
1. **Unmeasured Lumped $R$ and $C$ Parameters:** Heatsink thermal resistances ($R_{\text{hs-amb}} = 1.80 / 7.50\text{ K/W}$), enclosure air resistances ($R_{\text{air-amb}} = 1.50 / 6.00\text{ K/W}$), and TIM resistance ($0.40\text{ K/W}$) are **Class E modeling assumptions** contingent on physical MCPCB dimensions, fin geometry, and actual enclosure vents.
2. **Research Limit vs. Certified Safety:** The $41.0^\circ\text{C}$ line used in plots is a **research target benchmark** informed by IEC 60601-1 Clause 11.1 / ISO 13732-1. Simulation alone **cannot establish medical device safety compliance**, which requires certified environmental-chamber thermocouple testing under single-fault conditions.
3. **Fan Failure Hazard Identified:** Simulations show that under a $40^\circ\text{C}$ hot-field ambient (within Hyderabad's 2024 recorded NASA POWER maximum of $43.9^\circ\text{C}$), a stalled fan causes heatsink surface temperature to exceed $41.0^\circ\text{C}$—demonstrating that future hardware requires an NTC/thermal cutoff interlock.

---

## 5. Solar & Battery Autonomy Limitations
1. **Historical Satellite Reanalysis Resolution:** NASA POWER hourly 2024 data (`MERRA2 / SYN1DEG`) provides $0.5^\circ\text{–}1.0^\circ$ spatial averages at 1-hour temporal steps, smoothing sub-hourly cloud transients.
2. **Horizontal Stationary Panel Assumption:** Global Horizontal Irradiance (`ALLSKY_SFC_SW_DWN`) is used directly (tilted-plane transposition is not applied).
3. **Simplified Li-ion CV Taper:** While charge-acceptance efficiency (`0.96`), hourly self-discharge (`0.1%/day`), and full-battery curtailment are modeled, CV current tapering above ~80% SoC is approximated linearly rather than via an electrochemical equivalent-circuit model (ECM).

---

## 6. Integrated Adaptive Control & Virtual Lab Limitations (Phases 2A–3 Summary)
1. **Optical Photodiode Calibration Gap (`S6`):** Distance + thermal feedback alone cannot observe LED flux manufacturing bin variance or optical aging (`-15%` flux -> `-14.89%` error without inline irradiance sensor).
2. **Nominal MPC vs Severe Unmodeled Vent Blockage (`F4`):** Non-adaptive nominal MPC lacks an online $\Delta R_{\text{th}}$ estimator, triggering safety pre-abort earlier (`40.65°C`) than full-gain threshold cooling under `55%` airflow restriction.
3. **Hypothetical PWM Fan Scaling Laws:** Conductance exponent `0.7` and power exponent `2.2` are Category E assumptions pending anemometry/thermocouple bench verification.
4. **Wavelength-Specific Trade-Off at `z = 20 mm`:** Combined-flux optimization must preserve checkerboard balance (`3.07%` worst-channel CV at `p = 13.25 mm, z = 20 mm`) rather than perimeter-only Red distributions (`15.95%` Red / `19.44%` NIR CV).
5. **See Detailed Sub-Reports:** Full technical caveats are detailed in [LUMOVITA_PHASE2A_LIMITATIONS.md](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_PHASE2A_LIMITATIONS.md) and [LUMOVITA_PHASE2B_LIMITATIONS.md](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/reports/LUMOVITA_PHASE2B_LIMITATIONS.md).
