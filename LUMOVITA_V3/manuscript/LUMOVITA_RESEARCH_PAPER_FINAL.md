# LUMOVITA: A Computational Multiphysics Framework for Adaptive Optical Dosimetry, Thermal Management and Energy Optimization of Solar-Powered Multi-Wavelength LED Systems

**Gunda Swaran<sup>1,*</sup>**

<sup>1</sup> Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, Telangana, India  
<sup>*</sup> Corresponding Author: Gunda Swaran (Email: swarangunda023@gmail.com)

**Recommended Target Journal:** *Health and Technology* (Springer Nature / WHO & IUPESM; Scopus Q2 Hybrid Subscription Track, zero mandatory APC; alternative zero-mandatory-APC candidates assessed in `LUMOVITA_JOURNAL_SELECTION.md`).  
**Epistemological & Study Classification:** Purely computational multiphysics engineering framework and virtual prototype study (Version 3.0). No new physical hardware was fabricated, and no biological or clinical validation experiments were conducted.

---

## Abstract

Commercial multi-wavelength photobiomodulation (PBM) and antimicrobial blue-light (aBL) systems typically rely on fixed open-loop exposure timers, grid-dependent alternating-current power, and empirical thermal allowances, creating coupled optical dosing errors, overheating hazards, and reliability gaps when adapted for off-grid low-resource settings. This study presents **LUMOVITA V3.0**, a reproducible, strictly simulation-based multiphysics computational framework coordinating finite-array LED optics, boost-converter switch-current ceilings, receding-horizon predictive thermal management, and solar-battery energy scheduling. All quantitative outputs derive from a centralized, source-classified registry of `122` documented parameters (`config/parameters.json`), manufacturer LED/converter datasheets, and `8,784` hourly meteorological records (`2024`) for Hyderabad (`17.3850°N, 78.4867°E`) from the NASA POWER reanalysis dataset. Across a `6 × 6` array switching between dual red/near-infrared (`660 nm` + `850 nm`, Mode 1) and blue (`451 nm`, Mode 2) channels at a nominal `4.0 J/cm²` research fluence target, integrating datasheet-verified TPS61165 switch-current limits (`0.96 A` minimum ceiling below `3.28 V`), wavelength-fair SciPy checkerboard spacing optimization (`p = 13.26 mm, z = 20.0 mm`), and constrained receding-horizon thermal-optical control reduces stressed worst-channel optical non-uniformity (coefficient of variation, CV) from `7.95%` to `3.06%`, suppresses step-distance and hot-ambient (`35°C`) incident fluence errors from `-42.27%` to `-0.017%`, trims fan energy per `4.0 J/cm²` session by up to `96.7%` at `25°C` (`0.0041` vs `0.1234 Wh`), and increases simulated annual `16-session/day` completion from `5,696/5,856` (`160` infeasible thermal/energy events) to `5,853/5,856` (`0` infeasible events) at `₹0` additional hardware cost. Crucially, negative-result fault audits identify an unobservable `-14.89%` under-dose during `-15%` LED flux loss without inline irradiance sensing, earlier thermal abort (`40.65°C`) under unmodeled `55%` vent blockage, and physical infeasibility at `45°C` ambient under a `41.0°C` heatsink limit. All quantitative predictions require future physical bench characterization before clinical translation.

**Keywords:** Photobiomodulation, optical dosimetry, solar energy, LED array optimization, predictive thermal control, computational modelling, multiphysics optimization.

---

## 1. Introduction

Off-grid medical and health-technology instrumentation operating without stable mains electricity requires synchronized management of optical irradiance, battery state-of-charge (SoC), converter current limits, and waste heat rejection [1, 2]. In photobiomodulation (PBM) (`660 nm` red and `850 nm` near-infrared targeting mitochondrial cytochrome *c* oxidase) and antimicrobial blue-light (aBL, `450–451 nm` endogenous porphyrin sensitization) [3–7], biological responses follow a biphasic dose-response relationship in which both under- and over-dosing degrade mechanistic reproducibility [8, 9]. Clinical trials frequently suffer from variable incident surface irradiance across uneven target distances, thermal output droop at elevated LED junction temperatures, and non-uniform beam footprints, underscoring the importance of rigorous multi-parameter dosimetric reporting [9, 10].

Existing solar-powered LED phototherapy hardware has demonstrated real-world clinical feasibility in off-grid neonatal jaundice wards (`450–470 nm`) across Nigeria [11, 12], while portable Li-ion PBM patches (`830 nm`) have been bench-validated for wearable delivery [13]. However, documented prototypes generally rely on single-band emission, constant-current timers calibrated at one assumed working distance, or static passive heatsinks without real-time solar curtailment coordination. Conversely, dedicated optical engineering formulations have established finite-array Lambertian spacing criteria [14], camera-calibrated uniformity correction [15], and multipanel radiometric mapping [16] strictly under isothermal assumptions decoupled from low-voltage boost converter current limits and lithium battery autonomy.

Earlier exploratory work in this project assembled a qualitative physical LED illumination demonstrator (`LUMOVITA V1.0`, 2025) with temporary internal wiring modifications solely to verify qualitative illumination, followed by an unbuilt conceptual schematic (`LUMOVITA V2.0`). An independent engineering audit of V2.0 (`LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md`) uncovered driver power non-conservation, TPS61165 switch-current violation risks below `3.28 V`, omitted LED thermal droop, absent spatial non-uniformity metrics, synthetic thermal plots, and bibliographic inaccuracies. To resolve these gaps transparently without fabricating hardware or making unverified therapeutic claims, this paper introduces **LUMOVITA V3.0**, an open, deterministic computational research framework.

### 1.1 Research Objectives and Contributions
1. Construct an energy-conserving, datasheet-verified electrical, optical, three-node thermal, and solar-battery multiphysics simulation core anchored to a centralized single-source parameter registry (`122` parameters).
2. Formulate a wavelength-fair multi-channel LED checkerboard optimization and closed-loop distance-adaptive fluence integrator respecting boost converter switch-current ceilings (`TPS61165 I_LIM = 0.96 A`) and heatsink thermal constraints.
3. Implement a constrained receding-horizon predictive thermal controller coordinating LED drive current and active fan duty across ambient disturbances (`20–45°C`), airflow blockage, and sensor noise/latency perturbations against structurally mismatched plant models.
4. Couple full-year (`8,784 h`) NASA POWER `2024` Hyderabad solar irradiance profiles to exposure scheduling (`fixed`, `battery_aware`, and `adaptive_solar`) and quantify system feasibility via `1,000`-sample Monte Carlo sweeps, Spearman sensitivity rankings, a `9`-fault stress matrix, and an `8`-page Streamlit virtual research laboratory.

---

## 2. Related Work and Research Gap

Peer-reviewed solar phototherapy, PBM array design, and optical-thermal instrumentation studies span five domains compared in Table 1. While off-grid neonatal solar units (`Amadi et al., 2026 [11]`; `BMJ Innovations Study Team, 2024 [12]`) establish renewable feasibility, they address fixed overhead canopies rather than variable-distance compact hand-held arrays (`20–150 mm`). Conversely, analytical and experimental LED uniformity frameworks (`Moreno et al., 2006 [14]`; `Wang et al., 2022 [15]`; `Gerelli et al., 2026 [16]`) evaluate homogeneous emitter grids at constant temperature, overlooking a multi-wavelength failure mode uncovered during LUMOVITA V3.0 verification: optimizing `660 nm` + `850 nm` combined irradiance without wavelength-channel fairness lowers total CV to `2.34%` at `z = 20 mm` only by inducing `15.95%` Red and `19.44%` NIR single-channel CV distortion. Similarly, portable Li-ion PBM instrumentation (`Rujitanaroj et al., 2026 [13]`) operates open-loop without coupling real-time driver `I_LIM` derating or `41.0°C` research thermal bounds (`ISO 13732-1 [17]`, `IEC 60601-1 [18]`) into annual solar battery dispatch.

| Study / Platform | Primary Domain | Multi-Wavelength Channel Balance | Closed-Loop Distance + `I_LIM` Control | 3-Node Predictive Thermal Control | Full-Year Solar Scheduling | Key Reported Limitation / Gap |
|---|---|---|---|---|---|---|
| Amadi et al. (`2026`) [11] | Off-grid solar neonatal phototherapy | Single-band blue | Open-loop fixed canopy | Passive / ambient clinical venting | Field solar + battery hospital array | No variable-distance optical dosimetry or dual Red/NIR PBM channels |
| BMJ Innovations (`2024`) [12] | Solar phototherapy in rural clinics | Single-band blue | Open-loop timer | Fan-assisted enclosure | Field backup battery | No computational MPC cooling or irradiance uniformity feedback |
| Moreno et al. (`2006`) [14] | Analytical Lambertian LED spacing | Single-channel array | Isothermal analytical formula | None | None | Ignores thermal droop, multi-channel color balance, and driver limits |
| Wang et al. (`2022`) [15] | Camera-calibrated PDT LED uniformity | Single-channel array | Camera PWM offline calibration | Steady thermal assumption | Mains AC | Offline lab calibration; no portable battery or predictive thermal cap |
| Gerelli et al. (`2026`) [16] | Multipanel PBM irradiance mapping | Multi-panel spectral mapping | Fixed geometric mapping | Bench characterization | Mains AC | Radiometric characterization only; no real-time energy/thermal control |
| Rujitanaroj et al. (`2026`) [13] | Portable 830 nm Li-ion PBM patch | Single-band 830 nm | Constant-current fixed timer | Bench surface check | Portable Li-ion (non-PV) | No solar harvesting, adaptive distance loop, or MPC throttling |
| **LUMOVITA V3.0 (This Work)** | **Strictly computational co-design** | **Checkerboard 660/850/451 nm fairness** | **Discrete quadrature + TPS61165 `I_LIM`** | **2-tier SLSQP MPC + fallback** | **8,784 h NASA POWER dispatch** | **Unbuilt simulation platform; requires physical bench & optical verification** |

**Table 1.** Comparison against verified peer-reviewed literature (`references/LUMOVITA_VERIFIED_REFERENCES.csv`).

---

## 3. Proposed LUMOVITA Computational Architecture

The computational architecture preserves historical `V1.0` documentation and the audited `V2.0` archive while reorganizing `V3.0` (`Design A`) around five physically coupled subsystems depicted in **Figure 1**:

1. **Solar Harvesting & Li-Ion Storage (`5.0 Wp` PV + `CN3791` + `1S2P INR18650-25R`):** A polycrystalline photovoltaic panel (`V_mp = 9.0 V`, `I_mp = 0.556 A`, nominal `5.0 W`, `NOCT = 45°C`, temperature coefficient `-0.0040 K⁻¹`) feeds a `CN3791` MPPT charger (`4.20 V` termination, `η_chg = 0.90`) buffering two parallel `2,500 mAh` cells (`3.60 V` nominal, `5.0 Ah`, `18.0 Wh` nominal, `14.4 Wh` usable across `3.0–4.2 V` at `80%` DoD) protected by a `DW01A` + dual `FS8205A` PCM (`5.357 A` overcurrent limit at `150 mV / 28 mΩ`). Incompatible conceptual higher-voltage stacks (`Design B`) are retained strictly as infeasible failure-mode references.
2. **Switch-Limited Boost Illumination Driver (`TPS61165`):** A constant-current boost regulator (`R_sense = 0.57 Ω`, `V_FB = 0.200 V`, regulated bulk current `I_out = 350.88 mA`) drives two mutually exclusive banks on a `6 × 6` aluminum MCPCB (`36` emitters total):
   - **Mode 1 (`660 nm` Red + `850 nm` NIR):** `12` parallel `3S` strings (`6` Red `OSRAM GH CSSPM1.24`, `V_f ≈ 1.85 V`, + `6` NIR `OSRAM SFH 4710`, `V_f ≈ 1.48 V`) regulated at a `6.60 V` rail with passive resistive ballasts (`44.61 Ω` Red, `95.94 Ω` NIR; nominal branch currents `23.5 mA` Red / `22.5 mA` NIR scaled via `29.24 mA` bulk allocation).
   - **Mode 2 (`451 nm` Blue):** `18` parallel `2S` strings (`OSRAM GD CSSPM1.14`, `V_f ≈ 2.75 V`) regulated at a `6.20 V` rail (`19.49 mA/branch` at `350.88 mA` bulk).
   *(Phase 1 baseline branch power identity: Mode 1 LED electrical power `1.595 W` + ballast loss `0.721 W`, `η_drv = 87.97%`, `P_drv,in = 2.712 W` at `3.60 V`.)*
3. **Cooling Subsystem (`TPS61023` + `4010` 5V Fan):** Because direct battery drive (`3.0–4.2 V`) under-drives a nominal `5.0 V` blower, an auxiliary boost converter (`TPS61023`, `η_aux = 0.92`, `0.652 W` battery draw at `100%` duty) regulates `5.0 V` PWM-scaled airflow across the `60 g` aluminum heatsink (`3.364 W` Mode 1 total nominal system draw; `4.28 h` runtime at `80%` DoD).
4. **Integrated Controller:** Samples simulated distance (`z ∈ [20, 150] mm`), noisy/delayed heatsink temperature, and battery terminal voltage `V_bat(SoC)` at `1 Hz` (`Δt = 1.0 s`) to execute TPS61165 switch-current clamping, predictive fan/current modulation, trapezoidal incident fluence integration, and automatic target termination (`4.0 J/cm²`).
5. **Interactive Virtual Research Laboratory (`app.py`):** An `8`-page Streamlit + Plotly interface executing these exact live Python models and pre-computed annual/Monte Carlo CSV artifacts.

![LUMOVITA System Architecture and Integrated Closed-Loop Control](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig14_thermal_control_architecture.png)
*Figure 1. LUMOVITA V3.0 integrated closed-loop multiphysics control architecture coupling electrical switch-current limits, receding-horizon predictive thermal management, adaptive optical fluence quadrature, and NASA POWER solar scheduling.*

---

## 4. Mathematical Modelling

All subsystem equations use SI-consistent dimensional conversions centralized in `config/parameters.json` (total `122` parameters classified across datasheet `Class B`, analytical `Class C`, numerical `Class D`, and assumed `Class E`).

### 4.1 Electrical Boost Efficiency & Current-Limit Envelope
For boost ratio $D = 1 - \frac{\eta_{\text{nom}} V_{\text{bat}}}{V_{\text{rail}}}$ and continuous inductor ripple $\Delta I_L = \frac{V_{\text{bat}} D}{f_{\text{sw}} L}$ ($f_{\text{sw}} = 1.2\text{ MHz}$, $L = 10\,\mu\text{H}$), the peak switch current is:

$$I_{\text{peak}} = \frac{I_{\text{out}}}{1 - D} + \frac{\Delta I_L}{2}$$

Below $V_{\text{bat}} = 3.28\text{ V}$ in Mode 1 (`3.18 V` in Mode 2), TPS61165 guaranteed minimum switch current ($I_{\text{LIM,min}} = 0.96\text{ A}$, versus `1.20 A` typical) limits maximum deliverable LED current $I_{\text{out,max}}(V_{\text{bat}})$. Analytical converter efficiency combines switch conduction ($R_{\text{DS(on)}} = 0.25\,\Omega$), inductor DCR ($0.12\,\Omega$), Schottky forward drop ($0.45\text{ V}$), quiescent loss, and switching overlap loss while conserving $P_{\text{bat}} = P_{\text{LED}} + P_{\text{ballast}} + P_{\text{drv,loss}} + P_{\text{aux}}$ (**Figure 2**).

![Electrical Operating Envelope and TPS61165 Current Limit](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig1_electrical_operating_envelope.png)
*Figure 2. Modelled TPS61165 boost converter operating envelope across 1S2P battery terminal voltage (`3.0–4.2 V`), highlighting the `0.96 A` guaranteed minimum switch-current limit below `3.28 V`, conversion efficiency, and subsystem power breakdown.*

### 4.2 Finite-Array Lambertian Optical Superposition & Fluence Quadrature
Each LED emitter $k \in \{1,\dots,36\}$ located at $(x_k, y_k, 0)$ with datasheet semi-angle $\theta_{1/2}$ yields Lambertian order $m = -\frac{\ln 2}{\ln(\cos \theta_{1/2})}$. Given wavelength-specific radiant power $\Phi_{e,k}(I_{\text{branch}}, T_j)$ incorporating thermal droop $\Phi_e(T_j) = \Phi_{e,25}[1 + \alpha_T (T_j - 25^\circ\text{C})]$, incident planar irradiance ($\text{mW/cm}^2$) at target coordinate $(x, y, z)$ in air is:

$$E_\lambda(x, y, z, t) = \sum_{k \in S_\lambda} \frac{(m+1)\,\Phi_{e,k}(I_k(t), T_j(t))}{2\pi} \cdot \frac{z^{m+1}}{\left[(x - x_k)^2 + (y - y_k)^2 + z^2\right]^{(m+3)/2}}$$

Uniformity metrics across the `40 × 40 mm` evaluation zone (`81 × 81` grid) include spatial mean $\bar{E}$, min-to-max ratio $E_{\min}/E_{\max}$, and coefficient of variation $\text{CV}_\lambda = 100\% \cdot \sigma(E_\lambda)/\bar{E}_\lambda$. Accumulated incident radiant fluence ($\text{J/cm}^2$) integrates time-varying mean irradiance via discrete trapezoidal quadrature ($1\text{ s}$ step):

$$H(t_N) = \sum_{n=1}^{N} \frac{10^{-3}}{2}\left[\bar{E}(t_{n-1}) + \bar{E}(t_n)\right](t_n - t_{n-1})$$

Note that $H$ represents **incident surface fluence in air**, not absorbed tissue photon dose.

### 4.3 Coupled 3-Node Dynamic Thermal Network
Semiconductor junction temperature $T_j$, MCPCB/heatsink temperature $T_{\text{hs}}$, and enclosure air temperature $T_{\text{air}}$ obey coupled energy balance equations integrated using RK4/RK2 solvers:

$$C_j \frac{dT_j}{dt} = Q_{\text{LED}} - \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}}$$

$$C_{\text{hs}} \frac{dT_{\text{hs}}}{dt} = \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}} + Q_{\text{ballast}} + \gamma_{\text{hs}} Q_{\text{drv}} - \frac{T_{\text{hs}} - T_{\text{amb}}}{R_{\text{hs-amb}}(u_{\text{fan}})} - \frac{T_{\text{hs}} - T_{\text{air}}}{R_{\text{hs-air}}}$$

$$C_{\text{air}} \frac{dT_{\text{air}}}{dt} = (1 - \gamma_{\text{hs}}) Q_{\text{drv}} + \frac{T_{\text{hs}} - T_{\text{air}}}{R_{\text{hs-air}}} - \frac{T_{\text{air}} - T_{\text{amb}}}{R_{\text{air-amb}}(u_{\text{fan}})}$$

where $Q_{\text{LED}} = P_{\text{LED,elec}} - \Phi_{e,\text{total}}$ guarantees optical-electrical-thermal energy conservation ($Q_{\text{total}} = P_{\text{in,total}} - \Phi_{e,\text{total}}$), and convective conductances scale with PWM fan duty $u_{\text{fan}} \in [0, 1]$ via parameterized Category E curves ($R^{-1}(u_{\text{fan}}) = R_{\text{pass}}^{-1} + (R_{\text{act}}^{-1} - R_{\text{pass}}^{-1})\,u_{\text{fan}}^{0.7}$ and $P_{\text{fan}} = P_{\text{fan,max}}\,u_{\text{fan}}^{2.2}$). The research heatsink cap is set at $T_{\text{hs}} \le 41.0^\circ\text{C}$ ($T_j \le 85.0^\circ\text{C}$).

### 4.4 Photovoltaic Harvesting & Battery Conservation
For NASA POWER hourly global horizontal irradiance $G(h)$ ($\text{W/m}^2$) and ambient temperature $T_{\text{amb}}(h)$ across `8,784 h` in 2024:

$$T_{\text{cell}}(h) = T_{\text{amb}}(h) + \frac{\text{NOCT} - 20}{800} G(h), \qquad P_{\text{PV}}(h) = P_{\text{mp,STC}} \frac{G(h)}{1000}\left[1 + \gamma_{\text{pv}}\,(T_{\text{cell}}(h) - 25)\right]$$

Battery stored energy $E_{\text{bat}}(h) = \text{SoC}(h)\,C_{\text{nom}}$ updates over step $\Delta h = 1\text{ h}$ while enforcing $\text{SoC}_{\min} = 0.20$ and $\text{SoC}_{\max} = 1.00$, explicitly logging curtailed solar energy $E_{\text{curt}}(h)$ above $100\%$ SoC and hourly self-discharge (`0.1%/day`) so global annual residuals remain $\le 4.2 \times 10^{-12}\text{ Wh}$.

---

## 5. Adaptive Control and Multi-Objective Optimization

### 5.1 Wavelength-Fair Checkerboard Geometry Optimization
To prevent combined-flux optimization from skewing single wavelengths, SciPy `L-BFGS-B` + bounded sweeps minimize a normalized composite scalar objective over pitch $p \in [6.0, 14.0]\text{ mm}$ and nominal distance $z_0 \in [20, 100]\text{ mm}$ under equal $N = 36$ emitter count and drive power:

$$J(p, z_0) = w_{\text{cv}}\,\frac{\max(\text{CV}_{\text{Red}}, \text{CV}_{\text{NIR}}, \text{CV}_{\text{tot}})}{\text{CV}_{\text{ref}}} + w_E\,\frac{E_{\text{sess}}}{E_{\text{ref}}} + w_t\,\frac{t_{\text{exp}}}{t_{\text{ref}}}$$

Weights $w = (0.50, 0.35, 0.15)$ identify a balanced operating point ($p = 13.26\text{ mm}, z_0 = 20.0\text{ mm}$) compared against sensitivity sweeps (`w_cv ∈ [0.25, 0.80]`). We explicitly treat these solutions as weighted-sum engineering compromises rather than a global Pareto frontier.

### 5.2 Integrated Predictive Optical-Thermal-Energy Algorithm
Controller states remain separated from perturbed plants (random $R_{\text{th}}/C_{\text{th}}$ mismatch, fan degradation, noisy delayed thermistor observations). Algorithm 1 details the receding-horizon step executed every $\Delta t = 1\text{ s}$.

```text
Algorithm 1: Integrated Adaptive Optical-Thermal-Energy Control Step
Input: Noisy sensor T_hs_meas(t-tau), distance z_meas(t), battery V_bat(t), target H_ref, limit T_lim = 41.0 C
Output: Clamped LED current I_cmd(t), PWM fan duty u_fan(t), termination flag

1. Compute switch-limited bulk ceiling I_max_elec(V_bat) enforcing TPS61165 I_pk <= 0.96 A below 3.28 V.
2. Predict open-loop nominal thermal trajectory T_pred[1..Hp] (Hp = 20 s, 5-tick ZOH blocks) from state estimator.
3. If max(T_pred) > T_lim - 0.15 C or T_hs_meas >= T_lim:
     Solve bounded SLSQP optimization over (u_fan, I_scale) minimizing fan + battery energy subject to
     predicted T_hs <= 39.8 C (pre-backoff) and remaining dose feasibility;
     If SLSQP fails or stalls: execute deterministic 5x5 coarse grid fallback preserving <= T_lim.
   Else:
     Maintain I_cmd = min(I_nom, I_max_elec) and zero/minimal u_fan until proactive threshold.
4. Apply (I_cmd, u_fan) to physical/perturbed plant; integrate instantaneous E(t) via trapezoidal H(t).
5. Terminate session when H(t) >= H_ref (SUCCESS), t >= 3600 s (TIMEOUT), SoC <= 0.20 (LOW_SOC), or T_hs >= T_lim (THERMAL_ABORT).
```

Across hourly annual cycles, the **Adaptive Solar Manager** inspects live SoC, hourly PV forecast $P_{\text{PV}}(h)$, and temperature-adjusted session cost $E_{\text{sess}}(T_{\text{amb}})$ to dynamically defer non-urgent midday hot-hour or cloud-trough requests toward high-solar windows while honoring a `20%` hardware DoD floor (`22%` battery reserve).

---

## 6. Computational Experimental Methodology

All simulations executed deterministically in Python `3.12.10` (`NumPy 2.x`, `SciPy 1.14+`, `Pandas 2.2+`, deterministic master seed `20261215`) on standardized `4.0 J/cm²` (`40 × 40 mm`) targets:
* **Optical Matrix Experiments:** Five equal-power arrangements (`striped`, `checkerboard`, `concentric`, `symmetric_group`, `numeric_opt`), `10` disturbance profiles (`S1–S10`, including `+30 mm` step changes, `-15%` flux perturbations, and `<3.28 V` battery tests), and `1,000`-sample optical Monte Carlo sweeps.
* **Thermal & Robustness Matrix:** Five cooling strategies (`passive`, `constant_active`, `reactive`, `predictive_thermal`, `integrated_optical_thermal`) across `20–45°C` ambients, fan degradation/failure, restricted airflow (`45%` cooling), and `500`-sample separated controller/plant Monte Carlo runs.
* **Annual Energy & Integrated Benchmark:** Five system architectures (**A: Phase 1 Baseline**; **B: Optical Optimized**; **C: Adaptive Optical**; **D: Integrated Opt-Thermal**; **E: Integrated Opt-Th-Energy**) evaluated identically under stressed `35°C` ambient + `+30 mm` working-distance step (`t = 180 s`) + `8,784 h` Hyderabad 2024 solar (`12` & `16` exposures/day, `80%` aged battery, `+4°C` climate shift, `5`-day monsoon overcast streak `2024-08-31..09-04`).
* **Fault & Uncertainty Integration:** Convergence checks across `N ∈ {100, 250, 500, 1000}` samples, Spearman rank correlation (`ρ`), and a `9`-scenario integrated fault stress suite (`F1–F9`).

---

## 7. Results and Discussion

### 7.1 Wavelength-Specific Optics & Geometry Optimization
At Phase 1 baseline geometry (`checkerboard, p = 8.0 mm, z = 50.0 mm`), finite-array Mode 1 delivers `5.871 mW/cm²` combined mean irradiance (`4.218 mW/cm²` Red `660 nm`, `1.653 mW/cm²` NIR `850 nm`, spatial CV `7.95%`), while Mode 2 Blue delivers `9.173 mW/cm²` (`CV = 7.21%`) (**Figure 3**). Sweeping five equivalent `36`-LED layouts reveals why wavelength balance matters: unweighted numerical perimeter placement reaches low combined CV (`2.34%` at `z = 20 mm`) by pushing Red emitters to edges and collapsing per-channel uniformity (`15.95%` Red CV / `19.44%` NIR CV). Enforcing wavelength-fair checkerboard SciPy optimization achieves **`3.061%` worst-channel CV** (`p = 13.26 mm, z = 20.0 mm`, `61.5%` relative uniformity improvement over baseline `7.95%`, **Figure 4**).

![Wavelength-Specific Optical Irradiance Maps](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig5_wavelength_irradiance_maps.png)
*Figure 3. Separated baseline planar irradiance distributions across the `40 × 40 mm` target region (`z = 50 mm`) for Mode 1 Red (`660 nm`), Mode 1 NIR (`850 nm`), Combined Mode 1, and Mode 2 Blue (`451 nm`).*

![LED Arrangement Comparison](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig7_led_arrangement_comparison.png)
*Figure 4. Equal-power `36`-LED arrangement uniformity and session energy comparison across striped, checkerboard, concentric, symmetric-group, and constrained layouts.*

### 7.2 Adaptive Optical Tracking Under Distance & Voltage Constraints
Under constant baseline distance (`50 mm`, `S1`), adaptive feedback trims fluence error from `-1.14%` to `+0.130%`. Under a `+30 mm` outward step (`S2`, `50 -> 80 mm`), fixed timers under-dose by **`-38.87%`** (`2.445 J/cm²`), whereas adaptive quadrature maintains **`+0.010%`** (`4.0004 J/cm²`, **Figure 5**). Under inward motion (`S3`, `50 -> 30 mm`), fixed operation over-doses by **`+61.45%`** while adaptive stops at **`+0.091%`**. Critically, at low battery state (`<3.28 V`, `S8`), unguarded open-loop switching induces **`679` TPS61165 peak-switch limit violations** (`1.062 A > 0.96 A`), which adaptive `I_LIM` throttling reduces to **`0` violations** while delivering **`4.003 J/cm²` (`+0.087%`)**. Mode 2 Blue step response (`S10`) similarly drops error from `-30.73%` to `+0.106%`.

![Adaptive Optical Fluence Tracking](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig10_time_varying_distance_fluence_tracking.png)
*Figure 5. Time-domain working distance perturbations and real-time accumulated incident fluence comparing fixed timers vs adaptive closed-loop control across Mode 1 (`660+850 nm`) and Mode 2 (`451 nm`).*

### 7.3 Predictive Thermal Management Performance
Across nominal `20–35°C` ambients (**Figure 6**), constant active fan cooling wastes continuous `0.1234 Wh/session` (`0.630 Wh` total) and fails to stop fixed-timer under-dosing (`-6.66%` at `35°C` due to thermal LED droop). Integrated optical-thermal MPC preserves `0.000°C` overshoot above `41.0°C`, cuts `25°C` fan draw by `100%` (`0.000 Wh` passive window, `-17.4%` total battery energy `0.520` vs `0.630 Wh`), and limits `35°C` fan draw to `0.0041 Wh` (`-96.7%` fan energy vs constant active, peak `T_hs = 38.56°C`) while completing exact `4.001 J/cm²` dosing (`+0.016%` error). At `40°C` ambient (`1°C` below cutoff), all strategies detect thermal boundary risk and terminate safely (`T_hs = 40.34–40.70°C`); at `45°C`, immediate pre-start infeasibility lock (`0.00 s`) blocks operation (`0` hardware risk).

![Predictive Thermal Control Comparison](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig15_temperature_time_comparison.png)
*Figure 6. Simulated 3-node thermal trajectories (`T_hs` vs `41.0°C` limit) comparing passive, constant active, reactive threshold, predictive thermal, and integrated optical-thermal control strategies across nominal and hot ambient stress.*

### 7.4 Solar & Battery Autonomy Over NASA POWER 2024
Using `8,784` hourly records for Hyderabad (`19.81 Wh/day` annual mean PV harvest; `28.83 Wh` clear peak `2024-05-03`; `20.40 Wh` median `2024-09-12`; `13.93 Wh` overcast P10 `2024-06-30`), adaptive solar scheduling outperforms fixed dispatch across all annual stressed cohorts (**Table 2**, **Figure 7**):
* **`Annual_2024_16perDay` (`5,856` requests):** Fixed dispatch incurs `160` failures (`14` battery depletion shutdowns, `146` midday overheating aborts, `97.27%` completion, `3,598.0 Wh`), whereas `adaptive_solar` finishes **`5,853/5,856` (`99.95%`, `0` infeasible events, `min SoC = 24.84%`, `3,104.5 Wh`)**.
* **`HotAmbientPlus4C_Annual_16perDay`:** Shifting sessions away from `>39.5°C` peak afternoons trims failed attempts from `542` (`fixed`) to **`0` (`adaptive_solar`, `97.06%` completed, `674` safely deferred)**.
* **`Consec5LowSolar` (`2024-08-31..09-04`, `38.71 Wh` 5-day yield):** Fixed drops to `48/80` (`60.0%`, `32` brownouts at `20.0%` floor); `adaptive_solar` reaches `64/80` (`80.0%`, `min SoC = 20.52%`, zero forced exhaustion). On standalone mild days (`Typical`, `OvercastP10`), all three strategies reach `12/12` (`100%`), where `adaptive_solar` still trims battery demand by `14.7–16.1%`.

| Scenario (`2024` NASA POWER) | Strategy | Requested | Completed (`%`) | Infeasible (`Th/En`) | Consumed (`Wh`) | Solar Util (`%`) | Min SoC (`%`) | Max Global Resid (`Wh`) |
|---|---|---|---|---|---|---|---|---|
| `Annual_2024_12perDay` | `fixed` | 4,392 | 4,246 (96.68%) | 146 (146 / 0) | 2,682.9 | 38.71% | 38.30% | `-4.19e-12` |
| `Annual_2024_12perDay` | `adaptive_solar` | 4,392 | **4,389 (99.93%)** | **0 (0 / 0)** | **2,337.9** | 33.76% | **57.16%** | `-6.06e-13` |
| `Annual_2024_16perDay` | `fixed` | 5,856 | 5,696 (97.27%) | 160 (146 / 14) | 3,598.0 | 51.81% | 20.00% | `-2.48e-12` |
| `Annual_2024_16perDay` | `battery_aware` | 5,856 | 5,643 (96.36%) | 0 (0 / 0) | 2,988.8 | 43.07% | 24.84% | `-9.04e-13` |
| `Annual_2024_16perDay` | `adaptive_solar` | 5,856 | **5,853 (99.95%)** | **0 (0 / 0)** | **3,104.5** | 44.73% | **24.84%** | `-4.49e-13` |
| `Consec5LowSolar` (5 days) | `fixed` | 80 | 48 (60.00%) | 32 (0 / 32) | 35.61 | 100.00% | 20.00% | `1.69e-14` |
| `Consec5LowSolar` (5 days) | `adaptive_solar` | 80 | **64 (80.00%)** | **3 (0 / 3)** | 33.46 | 100.00% | **20.52%** | `1.33e-14` |
| `HotAmbientPlus4C` (`+4°C`) | `fixed` | 5,856 | 5,314 (90.74%) | 542 (527 / 15) | 3,381.8 | 49.58% | 20.00% | `-1.14e-12` |
| `HotAmbientPlus4C` (`+4°C`) | `adaptive_solar` | 5,856 | **5,684 (97.06%)** | **0 (0 / 0)** | **3,070.8** | 45.05% | **24.29%** | `6.36e-13` |

**Table 2.** Annual and stressed NASA POWER `2024` energy scheduling comparison (`reports/LUMOVITA_ENERGY_COMPARISON.csv`).

![Solar and Battery SoC Profiles](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig28_energy_management_soc.png)
*Figure 7. Simulated annual (`8,784 h`) battery State-of-Charge (SoC) dynamics and monsoon reserve preservation comparing fixed open-loop vs adaptive solar-aware dispatch.*

### 7.5 Integrated Configurations A–E & Virtual Research Lab
Under the combined `35°C` + `+30 mm` working-distance step stressed benchmark (**Table 3**, **Figure 8**), **Config E (`Integrated Opt+Thermal+Energy`)** unifies every subsystem improvement: worst-channel spatial CV drops `61.5%` (`7.95% -> 3.061%`), fluence error drops from `-42.27%` to `-0.017%` (`3.999 J/cm²`), session electrical energy halves relative to Config C (`1.224 -> 0.603 Wh`, `-50.7%`) while fan draw drops `98.0%` (`0.240 -> 0.0047 Wh`), and annual completion rises from `5,696` (`160` infeasible) to `5,853/5,856` (`0` infeasible). **Figure 10** illustrates live interactive execution inside the `8`-page Streamlit virtual research laboratory (`app.py`), whose page outputs directly invoke these validated physics engines without hardcoded numbers.

| Config ID | Geometry (`p, z₀`) | Worst-Ch CV (`%`) | Max `T_hs` (`°C`) | Achieved Fluence (`J/cm²`) | Error (`%`) | Session (`Wh`) | Fan (`Wh`) | Time (`min`) | Annual (`16/d`) Completed / Infeas |
|---|---|---|---|---|---|---|---|---|---|
| **A: Phase 1 Baseline** | `8.0 mm, 50 mm` | `7.950%` | `36.70` | `2.309` | `-42.27%` | `0.630` | `0.1234` | `11.35` | `5,696 / 160` |
| **B: Optical Optimized** | `13.26 mm, 20 mm` | **`3.061%`** | `36.69` | `2.634` | `-34.14%` | `0.433` | `0.0849` | `7.81` | `5,696 / 160` |
| **C: Adaptive Optical** | `8.0 mm, 50 mm` | `7.950%` | `36.70` | **`4.001`** | `+0.022%` | `1.224` | `0.2397` | `22.05` | `5,696 / 160` |
| **D: Int. Opt + Thermal** | `8.0 mm, 50 mm` | `7.950%` | `38.57` | **`3.999`** | `-0.030%` | `1.001` | **`0.0086`** | `22.28` | `5,643 / 0` |
| **E: Int. Opt+Th+Energy** | `13.26 mm, 20 mm` | **`3.061%`** | `38.56` | **`3.999`** | **`-0.017%`** | **`0.603`** | **`0.0047`** | `13.43` | **`5,853 / 0`** |

**Table 3.** Quantitative comparison of Architectures A–E under stressed `35°C` ambient + `+30 mm` step disturbance (`reports/LUMOVITA_FINAL_COMPARISON.csv`).

![Multiphysics Trade-offs Configs A-E](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig30_multiphysics_a_to_e_comparison.png)
*Figure 8. Five-architecture (`A–E`) stressed benchmark comparison and weighted-sum geometry objective trade-off curves.*

![Interactive Virtual Research Laboratory](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig33_virtual_research_laboratory.png)
*Figure 10. Captured execution views of the LUMOVITA V3.0 Streamlit Virtual Research Laboratory (`app.py`): (a) Page 2 interactive coupled subsystem schematic with live operating points; (b) Page 3 real-time finite-array `660/850/451 nm` irradiance simulator.*

---

## 8. Uncertainty, Sensitivity, and Negative Fault Analysis

Across `1,000` optical Monte Carlo samples (`seed 20261215`, datasheet spreads + assumed Gaussian tolerances, **Table 4**), baseline Mode 1 mean irradiance spans `4.432–6.395 mW/cm²` (`5.370 ± 0.598 mW/cm²`, `P5–P95`) with CV `8.150 ± 0.572%`. Across `500` separated controller/perturbed-plant runs (`N=100..1000` convergence verified), integrated MPC holds peak `T_hs = 34.04 ± 3.67°C` (`P95 = 38.55°C < 41.0°C`) with `+0.094 ± 8.39%` fluence error (`P5–P95: -13.12% to +13.41%` driven by uncalibrated LED flux spreads). Spearman rank correlation (**Figure 9**) identifies **ambient temperature (`ρ = +0.953`)** as the dominant driver of peak heatsink temperature (exceeding heatsink thermal resistance `ρ = +0.207`), while **working distance (`ρ = -0.775`)** and **LED radiant flux (`ρ = +0.585`)** dominate delivered optical irradiance. Across annual battery autonomy (`N = 1,000`, `±12%` solar spread + `±4%` cell capacity), the Energy Autonomy Ratio stays above unity (`1.776 ± 0.284`, `P5 = 1.339`).

| Domain & Output Metric (`N` Samples) | Mean ± SD | P5 – P95 Interval | Uncertainty Basis |
|---|---|---|---|
| Optical: Mode 1 Mean Irradiance (`N=1000`) | `5.370 ± 0.598 mW/cm²` | `4.432 – 6.395 mW/cm²` | LED datasheet + assumed geometry/distance tolerances |
| Optical: Mode 1 Spatial CV (`N=1000`) | `8.150 ± 0.572%` | `7.219 – 9.100%` | Assumed SMD placement (`±0.2 mm`) & viewing spread |
| Thermal: Separated Peak `T_hs` (`N=500`) | `34.04 ± 3.67°C` | `27.60 – 38.55°C` | Perturbed `R_th`, `C_th`, fan scale, noise & lag; assumed `T_amb` |
| Thermal: Separated Fluence Error (`N=500`) | `+0.094 ± 8.39%` | `-13.12% to +13.41%` | Dominated by unobservable LED flux bin variance (`-15%/+15%`) |
| Energy: Usable Capacity (`N=1000`) | `14.414 ± 0.605 Wh` | `13.434 – 15.393 Wh` | Samsung 25R datasheet nominal + assumed `±4%` cell spread |
| Energy: Annual EAR @ `16/day` (`N=1000`) | `1.776 ± 0.284` | `1.339 – 2.246` | NASA POWER `2024` + assumed `±12%` multi-year PV spread |

**Table 4.** Consolidated Monte Carlo uncertainty distributions (`reports/LUMOVITA_FINAL_UNCERTAINTY.csv`).

![Uncertainty Convergence and Spearman Sensitivity](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig31_sensitivity_convergence.png)
*Figure 9. Monte Carlo sample convergence (`N = 100` to `1,000`) and Spearman rank correlation (`ρ`) sensitivity rankings for optical irradiance and peak heatsink temperature.*

Nine targeted fault stress experiments (`reports/LUMOVITA_FAULT_ANALYSIS.csv`) expose both strengths and critical negative boundaries (**Table 5**):
* **Controlled Containment (`F1`, `F9`):** Under complete fan stall at `35°C` (`F1`) or triple-stress corner (`F9`: `40°C`, `<3.28 V`, `50%` fan), safety shutdown intercepts at `40.74°C` / `40.79°C` strictly below `41.0°C`.
* **Genuine Negative Finding 1 (`F6: -15% LED Flux`):** Without a live photodiode irradiance sensor, distance + thermal observers cannot see LED flux aging or manufacturing bin droop, causing an uncorrected **`-14.89%`** under-dose (`3.404 J/cm²`).
* **Genuine Negative Finding 2 (`F4_restricted_vent` from Phase 2B):** Unmodeled `55%` enclosure vent blockage pushes the nominal MPC model to abort earlier (`40.65°C`, `2.48 J/cm²`) than full-gain threshold cooling (`38.79°C`, `3.65 J/cm²`), proving that real hardware requires an online recursive $R_{\text{th}}$ estimator.

| Fault ID | Category | Delivered Fluence (`J/cm²`) | Peak `T_hs` (`°C`) | Observed Computational Outcome |
|---|---|---|---|---|
| `F1_Complete_Fan_Failure_35C` | Thermal | `2.976` | `40.74` | `INFEASIBLE_THERMAL_LIMIT` (safe cutoff `<41.0°C`) |
| `F2_Partial_Fan_Deg_50pct_35C` | Thermal | `4.004` | `38.98` | `TARGET_FLUENCE_REACHED` (compensated safely) |
| `F3_Low_Battery_Voltage_lt3v28` | Electrical | `4.003` | `26.66` | `TARGET_FLUENCE_REACHED` (`0` I_LIM violations vs `679` fixed) |
| `F4_Insufficient_Solar_5DayMonsoon` | Solar Energy | `3.200` | `31.00` | `64/80` completed vs `48/80` fixed (`SoC >= 20.5%`) |
| `F5_Working_Distance_Step_50_80mm` | Optical | `4.000` | `26.67` | `TARGET_FLUENCE_REACHED` (`+0.01%` vs `-38.9%` fixed) |
| `F6_Reduced_LED_Flux_Minus15pct` | Optical Negative | `3.404` | `26.67` | **`UNOBSERVABLE_FLUX_GAP (-14.89% error; photodiode needed)`** |
| `F7_Sensor_Noise_0p8C_Lag_6s` | Telemetry | `3.984` | `38.68` | `TARGET_FLUENCE_REACHED` (`0.0°C` overshoot) |
| `F8_Controller_Solver_Fallback` | Software | `4.000` | `38.50` | `TARGET_FLUENCE_REACHED` (`736` grid fallback rescues) |
| `F9_WorstCase_Corner_40C_LowV_50Fan` | Combined Stress | `0.283` | `40.79` | `INFEASIBLE_THERMAL_LIMIT` (safe boundary stop) |

**Table 5.** Integrated nine-fault computational robustness summary (`reports/LUMOVITA_FAULT_ANALYSIS.csv`).

---

## 9. Limitations

In strict adherence to computational engineering transparency, the following structural limitations govern interpretation of every reported metric:
1. **No Physical V3.0 Prototype or Lab Validation:** V1.0 (2025) was purely a qualitative demonstrator; V2.0 and V3.0 were not fabricated. All quantitative values are computational model predictions (`Class B–E`), not laboratory measurements (`Class A`).
2. **No Biological or Clinical Validation:** Neither cellular ATP synthesis, wound closure, nor bacterial inactivation assays were performed; **incident surface fluence in air is NOT equivalent to absorbed tissue photon dose**, and this computational study establishes **zero clinical efficacy**.
3. **No Medical Device Safety Certification:** The `41.0°C` heatsink limit serves strictly as a computational research constraint inspired by ISO 13732-1 / IEC 60601-1 rather than certified Clause 11.1 compliance.
4. **Modelled Component Behavior & Assumed Spreads:** Switching transients (no cycle-by-cycle SPICE netlist), low-current LED $V_f$/WPE extrapolation (`~20–30 mA` vs `350 mA` datasheet pulses), PWM fan conductance exponents (`0.7 / 2.2`), and several Gaussian tolerance intervals (`Class E`) await bench thermocouple, curve-tracer, and integrating-sphere calibration.
5. **Telemetry & Estimator Gaps Identified by Negative Results:** Real prototypes require an inline irradiance photodiode (resolving `-14.89%` flux drift in `F6`), an online thermal resistance observer (preventing premature MPC lockups during airflow obstruction), an external ideal-diode load-sharing path on `CN3791`, and a hardware NTC thermal fuse interlock for `>40°C` ambients.

---

## 10. Conclusion and Future Work

LUMOVITA V3.0 delivers an open, audited, parameter-traceable multiphysics simulation framework (`34/34` passing automated verification checks) integrating wavelength-fair checkerboard array design (`3.06%` worst-channel CV), TPS61165 switch-current protection (`0` low-voltage violations), constrained receding-horizon thermal control (`-96.7%` fan energy at `35°C`), and full-year `2024` Hyderabad solar dispatch (`99.95%` completion at `16 exposures/day`, `≤ 4.2 × 10⁻¹² Wh` annual global conservation residual) alongside an interactive `8`-page virtual research laboratory. Future work will proceed sequentially from computational verification to hardware fabrication (`Design A` PCB + aluminum MCPCB), optical integrating-sphere and thermal-chamber calibration of `Class E` constants, online adaptive thermal resistance and photodiode feedback integration, and independent institutional ethics-approved pre-clinical safety evaluation prior to any clinical study.

---

## 11. Declarations

* **Funding:** No external grant funding or commercial sponsorship was received; all software tools used are free and open-source (`₹0` additional hardware/software cost).
* **Conflicts of Interest:** The author declares no competing financial or personal interests.
* **Author Contributions:** Gunda Swaran conceptualized the LUMOVITA architecture (V1.0–V3.0), established engineering specifications, directed iterative model formulation and audit resolution, reviewed computational outcomes, and approved the manuscript.
* **Data & Code Availability:** All Python simulation source code, centralized `parameters.json`, NASA POWER `2024` input extract, CSV output tables, `pytest` verification scripts, and the Streamlit virtual laboratory (`app.py`) are packaged in `LUMOVITA_V3/`.
* **Ethics Applicability:** Not applicable; strictly computational engineering simulation without human participants, animal subjects, or clinical specimens.
* **AI-Assisted Research & Writing Disclosure:** In accordance with Springer Nature transparent authorship policies, generative AI coding and analytical agents assisted in auditing V2.0 mathematical errors, implementing modular Python/SciPy numerical solvers and automated `pytest` checks, and drafting/formatting manuscript text under continuous human direction, verification, and scientific responsibility of the corresponding author.

---

## 12. References

1. World Health Organization (2021) *WHO compendium of innovative health technologies for low-resource settings 2021: COVID-19 and other health priorities*. World Health Organization. ISBN 978-92-4-003250-7. https://www.who.int/publications/i/item/9789240032507
2. Sen CK (2021) Human Wound and Its Burden: Updated 2020 Compendium of Estimates. *Advances in Wound Care* 10(5):281–292. https://doi.org/10.1089/wound.2021.0026
3. Hamblin MR (2016) Photobiomodulation or low-level laser therapy. *Journal of Biophotonics* 9(11–12):1122–1124. https://doi.org/10.1002/jbio.201670113
4. de Freitas LF, Hamblin MR (2016) Proposed Mechanisms of Photobiomodulation or Low-Level Light Therapy. *IEEE Journal of Selected Topics in Quantum Electronics* 22(3):7000417. https://doi.org/10.1109/JSTQE.2016.2561201
5. Karu TI (2010) Multiple roles of cytochrome c oxidase in mammalian cells under action of red and IR-A radiation. *IUBMB Life* 62(8):607–610. https://doi.org/10.1002/iub.359
6. Ferraresi C, Kaippert B, Avci P, Huang YY, de Sousa MVP, Bagnato VS, Parizotto NA, Hamblin MR (2015) Low-level laser (light) therapy increases mitochondrial membrane potential and ATP synthesis in C2C12 myotubes with a peak response at 3–6 h. *Photochemistry and Photobiology* 91(2):411–416. https://doi.org/10.1111/php.12379
7. Wang Y, Wang Y, Wang Y, Murray CK, Hamblin MR, Hooper DC, Dai T (2017) Antimicrobial blue light inactivation of pathogenic microbes: State of the art. *Drug Resistance Updates* 33–35:1–22. https://doi.org/10.1016/j.drup.2017.10.002
8. Huang YY, Chen ACH, Carroll JD, Hamblin MR (2009) Biphasic Dose Response in Low Level Light Therapy. *Dose-Response* 7(4):358–383. https://doi.org/10.2203/dose-response.09-027.Hamblin
9. Miranda MB et al. (2026) Clinical dosimetry and efficacy of LED photobiomodulation for chronic lower-limb wound healing: a systematic review of randomized trials. *Lasers in Medical Science*. https://doi.org/10.1007/s10103-026-04928-y
10. Jenkins PA, Carroll JD (2011) How to report low-level laser therapy (LLLT)/photomedicine dose and beam parameters in clinical and laboratory studies. *Photomedicine and Laser Surgery* 29(12):785–787. https://doi.org/10.1089/pho.2011.9895
11. Amadi HO et al. (2026) Solar-powered phototherapy for severe neonatal hyperbilirubinemia in low-resource settings: a multicentre implementation study in Nigeria. *Frontiers in Pediatrics* 1967434. https://doi.org/10.3389/fped.2026.1967434
12. BMJ Innovations Study Team (2024) A solar-powered device for the treatment of neonatal hyperbilirubinaemia in hard-to-reach settings tested in Nigeria. *BMJ Innovations* 001286. https://doi.org/10.1136/bmjinnov-2024-001286
13. Rujitanaroj P et al. (2026) Development and technical validation of a portable photobiomodulation patch incorporating 830 nm light-emitting diodes for postoperative scar management. *Scientific Reports* 16. https://doi.org/10.1038/s41598-026-65904-8
14. Moreno I, Avendaño-Alejo M, Tzonchev RI (2006) Designing light-emitting diode arrays for uniform near-field irradiance. *Applied Optics* 45(10):2265–2272. https://doi.org/10.1364/AO.45.002265
15. Wang X, Xiong J, Hu X, Li Q (2022) Implementation and uniformity calibration of LED array for photodynamic therapy. *Journal of Innovative Optical Health Sciences* 2240004. https://doi.org/10.1142/S1793545822400041
16. Gerelli E, Wagnières G, Joniová J (2026) Radiometric and spectral characterization of multipanel planar light-emitting devices: a generalizable irradiance mapping approach for dose estimation. *Journal of Biomedical Optics* 31(5):055001. https://doi.org/10.1117/1.JBO.31.5.055001
17. International Organization for Standardization (2006) *ISO 13732-1:2006 Ergonomics of the thermal environment — Methods for the assessment of human responses to contact with surfaces — Part 1: Hot surfaces*. ISO. https://www.iso.org/standard/43558.html
18. International Electrotechnical Commission (2012) *IEC 60601-1:2005+AMD1:2012 Medical electrical equipment — Part 1: General requirements for basic safety and essential performance*. IEC. https://webstore.iec.ch/publication/2612
19. Dai T, Gupta A, Murray CK, Vrahas MS, Tegos GP, Hamblin MR (2012) Blue light for infectious diseases: *Propionibacterium acnes*, *Helicobacter pylori*, and beyond? *Drug Resistance Updates* 15(4):223–236. https://doi.org/10.1016/j.drup.2012.07.001
20. Chung H, Dai T, Sharma SK, Huang YY, Carroll JD, Hamblin MR (2012) The Nuts and Bolts of Low-Level Laser (Light) Therapy. *Annals of Biomedical Engineering* 40(2):516–533. https://doi.org/10.1007/s10439-011-0454-7
21. Whelan HT, Buchmann EV, Whelan NT, Turner SG et al. (2001) NASA light emitting diode medical applications from deep space to deep sea. *AIP Conference Proceedings (STAIF 2001)* 552:35–45. https://doi.org/10.1063/1.1357902
22. Alkire BC, Raykar NP, Shrime MG, Weiser TG, Bickler SW, Rose JA, Farmer PE et al. (2015) Global access to surgical care: a modelling study. *The Lancet Global Health* 3(6):e316–e323. https://doi.org/10.1016/S2214-109X(15)00115-4
23. Barolet D (2008) Light-emitting diodes (LEDs) in dermatology. *Seminars in Cutaneous Medicine and Surgery* 27(4):227–238. https://doi.org/10.1016/j.sder.2008.08.003
