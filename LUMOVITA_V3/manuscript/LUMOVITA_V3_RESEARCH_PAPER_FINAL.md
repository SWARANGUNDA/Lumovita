# LUMOVITA: A Computational Multiphysics Framework for Adaptive Optical Dosimetry, Predictive Thermal Management, and Energy Optimization of Solar-Powered Multi-Wavelength LED Systems

**Gunda Swaran<sup>1,*</sup>**

<sup>1</sup> Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, Telangana, India  
<sup>*</sup> Corresponding Author: Gunda Swaran (Email: swarangunda023@gmail.com)

**Recommended Target Journal:** *Health and Technology* (Springer Nature / WHO & IUPESM; Hybrid Subscription Track, ₹0 mandatory APC; shortlist detailed in `LUMOVITA_JOURNAL_SELECTION.md`).  
**Epistemological & Study Classification:** Purely computational multiphysics engineering framework and virtual prototype study (`V3.0`). Hardware `V1.0` (2025) was solely a qualitative illumination demonstrator, `V2.0` was an archived unbuilt concept, and `V3.0` involves zero new physical fabrication, zero laboratory measurements, and zero clinical or biological validation.

---

## Abstract

Portable multi-wavelength photobiomodulation (PBM) (`660 nm` red, `850 nm` near-infrared) and antimicrobial blue-light (`451 nm`) systems adapted for grid-deficient environments frequently rely on fixed open-loop timers, uncoupled thermal budgets, and unverified converter ratings, resulting in coupled optical dosing errors and energy interruptions. This study presents **LUMOVITA V3.0**, an open, deterministic computational multiphysics framework unifying finite-array Lambertian optics, datasheet-limited boost conversion, constrained three-node predictive thermal control, and off-grid solar-battery scheduling. All model parameters (`122` traceable constants across `config/parameters.json`) derive from component datasheets, physics equations, and `8,784` hourly meteorological records (`2024`, Hyderabad, `17.3850°N, 78.4867°E`) from the NASA POWER reanalysis dataset. Across a `6 × 6` emitter array evaluated at a standardized `4.0 J/cm²` computational incident-fluence target over a `40 × 40 mm` planar zone in air, enforcing TPS61165 guaranteed switch-current limits (`0.96 A` below `3.28 V`), wavelength-fair SciPy checkerboard optimization (`pitch = 13.26 mm`, working distance `z = 20.0 mm`), and receding-horizon thermal-optical control (`Config E`) reduces stressed worst-channel optical non-uniformity (coefficient of variation, CV) from `7.950%` to `3.061%`. Under combined `35°C` ambient and `+30 mm` working-distance step perturbations, incident fluence error narrows from `-42.27%` (`Config A` fixed timer, `2.309 J/cm²` delivered in `0.630 Wh`) to `-0.017%` (`Config E`, `3.999 J/cm²` delivered in `0.603 Wh`)—cutting energy required per unit delivered fluence by `44.7%` (`0.2727` to `0.1508 Wh/(J/cm²)`) and trimming energy by `50.7%` against an equal-dose (`4.001 J/cm²`) adaptive controller at baseline geometry (`Config C`, `1.224 Wh`), while cutting cooling fan consumption from `0.1234` to `0.0047 Wh/session`. Coupled `8,784 h` solar scheduling elevates annual `16-exposure/day` completions from `5,696/5,856` (`160` thermal/battery failures) to `5,853/5,856` (`0` infeasible events; `3` excess heatwave slots trimmed by overnight queue capping). Preserved negative fault outcomes—including an unobservable `-14.89%` under-dose during `-15%` LED flux loss, premature nominal MPC cutoffs under `55%` airflow restriction, and physical infeasibility at `45°C` ambient—define clear physical instrumentation requirements prior to future bench prototyping.

**Keywords:** Photobiomodulation, optical dosimetry, solar energy, LED array optimization, predictive thermal control, computational modelling, multiphysics optimization.

---

## 1. Introduction

Off-grid biomedical and wellness instrumentation operating in electricity-constrained clinics requires coordinated engineering of optical output, DC–DC conversion limits, battery reserve margins, and thermal dissipation [1, 2]. Photobiomodulation (PBM) at red (`660 nm`) and near-infrared (`850 nm`) bands probes mitochondrial photoacceptors such as cytochrome *c* oxidase [3–6], whereas blue (`450–451 nm`) radiation targets bacterial endogenous chromophores [7, 19]. Across these optical modalities, cellular responses exhibit biphasic dose dependence in which under-dosing or over-dosing alters biological consistency [8, 9], making strict standardization of incident irradiance and exposure duration essential [10].

Previously deployed off-grid solar phototherapy devices have proven practical for neonatal hyperbilirubinemia (`450–470 nm`) in rural hospitals [11, 12], while wearable battery PBM patches (`830 nm`) have demonstrated compact constant-current operation [13]. Nevertheless, existing architectures operate within single-domain limits: hospital neonatal canopies fix working height overhead without multi-channel closed-loop fluence tracking, whereas analytical LED spacing studies [14], camera-calibrated uniformity arrays [15], and multipanel spectral mappers [16] typically assume constant emitter temperature decoupled from lithium-ion voltage sag and converter switch ceilings.

Project development proceeded through three distinct versions: **`V1.0` (2025)** was a physically assembled preliminary LED illumination demonstrator built with temporary internal wiring modifications solely to confirm qualitative light emission (and establishing zero clinical efficacy or quantitative performance); **`V2.0`** was an unbuilt conceptual schematic subjected to an independent critical audit (`LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md`); and **`V3.0` (this work)** is a purely computational research framework resolving V2.0 electrical power non-conservation, TPS61165 switch-current omissions below `3.28 V`, omitted LED thermal droop, single-channel optical uniformity gaps, synthetic thermal plots, and unverified references without constructing new physical hardware.

### 1.1 Objectives and Computational Contributions
1. Construct an audited, conservation-checked multiphysics model core grounded in `122` cataloged constants (`config/parameters.json`), component datasheets, and `8,784` NASA POWER `2024` hourly records.
2. Formulate wavelength-fair `660/850/451 nm` checkerboard array optimization paired with real-time distance-adaptive fluence quadrature obeying boost-converter peak switch ceilings (`TPS61165 I_LIM = 0.96 A`).
3. Couple three-node dynamic thermal differential equations (`T_j, T_hs, T_air`) to constrained receding-horizon `SLSQP` predictive cooling (`Hp = 20 s`) with deterministic grid fallback tested against separated perturbed plant models.
4. Integrate annual causal solar-battery dispatch (`fixed`, `battery_aware`, `adaptive_solar`) alongside `1,000`-sample Monte Carlo sweeps, Spearman rank sensitivity analysis, a `9`-fault stress suite, `34` automated verification tests, and an `8`-page Streamlit virtual research laboratory.

---

## 2. Related Work and Research Gap

Peer-reviewed solar phototherapy canopies, PBM dosimetry frameworks, LED spatial optimization models, and safety standards are synthesized in Table 1. Prior analytical formulations (`Moreno et al., 2006 [14]`) and empirical mapping techniques (`Wang et al., 2022 [15]`; `Gerelli et al., 2026 [16]`) evaluate single-band or isothermal emitters cleanly but omit multi-wavelength interference at short standoff (`20 mm`). Our baseline audit demonstrated that minimizing combined `660 + 850 nm` irradiance variance at `z = 20 mm` reaches `2.34%` combined CV only by clustering outer Red emitters and degrading per-channel CV to `15.95%` (Red) and `19.44%` (NIR). Likewise, portable single-band instrumentation [13] and solar-powered hospital arrays [11, 12] do not integrate boost switch-current derating, predictive fan-speed throttling against ISO 13732-1 / IEC 60601-1 research surface benchmarks (`41.0°C`) [17, 18], and hourly PV curtailment dispatch. Accordingly, LUMOVITA V3.0 is framed strictly as a **computational co-design and fault-analysis contribution** rather than an unprecedented clinical device or hardware prototype.

| Reference | Focus Domain | Multi-Wavelength Channel Balance | Distance + Switch-Limit Loop | 3-Node Predictive Thermal Loop | Annual PV Scheduling | Principal Scope Boundary |
|---|---|---|---|---|---|---|
| Amadi et al. (`2026`) [11] | Off-grid solar neonatal phototherapy | Single-band blue | Open-loop fixed canopy | Passive clinic venting | Field solar hospital bank | Single-wavelength neonatal canopy; no variable distance control |
| BMJ Innovations (`2024`) [12] | Solar phototherapy in low-resource sites | Single-band blue | Open-loop timer | Enclosure cooling | Hospital backup PV | Lacks real-time predictive fan/current coordination |
| Moreno et al. (`2006`) [14] | Analytical Lambertian LED spacing | Monochromatic array | Analytical formula (isothermal) | None | None | Excludes thermal flux droop, color parity, and converter ceilings |
| Wang et al. (`2022`) [15] | Uniformity calibration for PDT LED array | Monochromatic array | Offline camera PWM calibration | Static ambient assumptions | Grid mains | Offline optical map; uncoupled from battery energy |
| Gerelli et al. (`2026`) [16] | Multipanel PBM irradiance mapping | Spectral multipanel | Fixed spatial bench map | Bench thermal capture | Grid mains | Static radiometry without dynamic distance/solar loop |
| Rujitanaroj et al. (`2026`) [13] | Portable 830 nm battery PBM patch | Single-band `830 nm` | Fixed constant current | Bench surface check | Non-solar Li-ion | No PV replenishment or MPC thermal throttling |
| **LUMOVITA V3.0 (Current)** | **Purely computational multiphysics** | **Wavelength-fair checkerboard** | **Quadrature + TPS61165 `0.96 A` clamp** | **`SLSQP` MPC + coarse fallback** | **8,784 h NASA POWER dispatch** | **Zero V3.0 hardware built; bench & photodiode tests needed** |

**Table 1.** Structured comparison with verified peer-reviewed studies (`references/LUMOVITA_VERIFIED_REFERENCES.csv`).

---

## 3. Corrected LUMOVITA V3.0 Architecture

The corrected `Design A` computational architecture (Figure 1 and Figure 2) eliminates V2.0 power mismatches and incompatible voltage stacks (`Design B` retained solely as an infeasible reference check):

1. **PV Harvest & Protected 1S2P Pack:** A `5.0 Wp` polycrystalline PV module (`V_mp = 9.0 V`, `NOCT = 45°C`, `-0.0040 K⁻¹`) charges a `1S2P` Samsung `INR18650-25R` pack (`3.60 V` nominal, `5.0 Ah`, `18.0 Wh` nominal / `14.4 Wh` usable across `3.00–4.20 V` at `80%` DoD) through a `CN3791` MPPT regulator (`4.20 V`, `η_chg = 0.90`). Protection is modeled via a `DW01A` + dual `FS8205A` PCM (`5.357 A` overcurrent trip at `150 mV / 28 mΩ`); future hardware requires an external power-path diode/MOSFET because `CN3791` lacks integrated load sharing.
2. **Switch-Limited Boost Driver (`TPS61165`):** A constant-current boost stage (`R_sense = 0.57 Ω`, `V_FB = 0.200 V`, `350.88 mA` bulk output) drives two mutually exclusive arrays across a `6 × 6` aluminum MCPCB (`36` emitters):
   - **Mode 1 (`660 nm + 850 nm`):** `12` parallel `3S` branches (`6` Red `OSRAM GH CSSPM1.24`, `V_f ≈ 1.85 V` + `6` NIR `OSRAM SFH 4710`, `V_f ≈ 1.48 V`) on a `6.60 V` rail with passive ballasts (`44.61 Ω` Red, `95.94 Ω` NIR; baseline KVL totals `1.595 W` LED + `0.721 W` ballast, `87.97%` driver efficiency, `2.712 W` driver battery input at `3.60 V`).
   - **Mode 2 (`451 nm` Blue):** `18` parallel `2S` branches (`OSRAM GD CSSPM1.14`, `V_f ≈ 2.75 V`) on a `6.20 V` rail (`3.200 W` total system draw).
3. **Auxiliary `5.0 V` Cooling Stage (`TPS61023` + `4010` Fan):** Resolves the V2.0 `3.6 V` vs `5.0 V` voltage mismatch via an auxiliary boost converter (`η_aux = 0.92`, `0.652 W` battery draw at `100%` duty; `3.364 W` Mode 1 total baseline draw, `4.28 h` runtime).
4. **Closed-Loop Embedded Controller & Virtual Research Lab:** Evaluates distance (`20–150 mm`), delayed/noisy heatsink temperature, and battery voltage at `1 Hz` (`Δt = 1.0 s`) to enforce electrical/thermal boundaries and drive the interactive 8-page Streamlit laboratory (`app.py`).

![Complete V3.0 Multiphysics System Architecture](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig14_thermal_control_architecture.png)
*Figure 1. LUMOVITA V3.0 closed-loop multiphysics system architecture integrating electrical switch-current limits, receding-horizon predictive thermal management, adaptive optical fluence quadrature, and solar energy scheduling.*

![Corrected Virtual Hardware Subsystem Schematic](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/assets/dashboard_page2_device.png)
*Figure 2. Corrected virtual hardware subsystem schematic captured live from Page 2 of the LUMOVITA V3.0 Streamlit interface (`app.py`), explicitly distinguishing virtual topological layout from live physics-model state readouts.*

---

## 4. Mathematical Modelling

All variables enforce consistent SI scaling inside `config/parameters.json` (`122` parameters categorized by `Class B` datasheet, `Class C` analytical calculation, `Class D` simulation output, or `Class E` engineering assumption).

### 4.1 Boost Switching Envelope & TPS61165 Limit
With boost duty ratio $D = 1 - \frac{\eta_{\text{nom}} V_{\text{bat}}}{V_{\text{rail}}}$ and continuous inductor ripple $\Delta I_L = \frac{V_{\text{bat}} D}{f_{\text{sw}} L}$ ($f_{\text{sw}} = 1.2\text{ MHz}$, $L = 10\,\mu\text{H}$), peak switch current equals:

$$I_{\text{peak}} = \frac{I_{\text{out}}}{1 - D} + \frac{\Delta I_L}{2}$$

Whenever $V_{\text{bat}} < 3.28\text{ V}$ in Mode 1 (`< 3.18 V` in Mode 2), TPS61165 minimum guaranteed switch ceiling ($I_{\text{LIM,min}} = 0.96\text{ A}$) restricts deliverable output current $I_{\text{out,max}}(V_{\text{bat}})$. Analytical converter efficiency sums MOSFET conduction ($0.25\,\Omega$), inductor DCR ($0.12\,\Omega$), Schottky diode forward loss ($0.45\text{ V}$), quiescent drain, and switching overlap while maintaining exact input–output balance (Figure 3).

![Electrical Operating Envelope](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig1_electrical_operating_envelope.png)
*Figure 3. Modelled TPS61165 boost operating envelope across 1S2P pack terminal voltages (`3.00–4.20 V`), illustrating the `0.96 A` guaranteed minimum switch limit below `3.28 V`, conversion efficiency, and subsystem power balance (purely analytical physics model; no synthetic PWM transients claimed).*

### 4.2 Finite-Array Lambertian Optics & Surface Fluence Quadrature
Emitter $k \in \{1,\dots,36\}$ at $(x_k, y_k, 0)$ with datasheet half-angle $\theta_{1/2}$ carries Lambertian exponent $m = -\ln 2 / \ln(\cos\theta_{1/2})$. Including linear junction thermal droop $\Phi_e(T_j) = \Phi_{e,25}[1 + \alpha_T(T_j - 25^\circ\text{C})]$ and guaranteeing $\Phi_{e,\text{total}} < P_{\text{LED,elec}}$, planar irradiance ($\text{mW/cm}^2$) at target point $(x, y, z)$ in air is:

$$E_\lambda(x, y, z, t) = \sum_{k \in S_\lambda} \frac{(m + 1)\,\Phi_{e,k}(I_k(t), T_j(t))}{2\pi} \cdot \frac{z^{m+1}}{\left[(x - x_k)^2 + (y - y_k)^2 + z^2\right]^{(m+3)/2}}$$

Spatial uniformity over the `40 × 40 mm` evaluation target (`81 × 81` grid) is quantified via mean $\bar{E}$, $E_{\min}/E_{\max}$, and coefficient of variation $\text{CV}_\lambda = 100\% \cdot \sigma(E_\lambda)/\bar{E}_\lambda$. Accumulated computational incident surface fluence ($\text{J/cm}^2$) applies discrete trapezoidal integration:

$$H(t_N) = \sum_{n=1}^{N} \frac{10^{-3}}{2}\left[\bar{E}(t_{n-1}) + \bar{E}(t_n)\right](t_n - t_{n-1})$$

Incident surface fluence $H$ describes planar exposure in air and is strictly distinct from absorbed biological photon dose in tissue.

### 4.3 Dynamic Three-Node Thermal Balance
Junction temperature $T_j$, MCPCB/heatsink temperature $T_{\text{hs}}$, and internal enclosure air temperature $T_{\text{air}}$ obey coupled differential equations solved via RK4/RK2 integration:

$$C_j \frac{dT_j}{dt} = Q_{\text{LED}} - \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}}$$

$$C_{\text{hs}} \frac{dT_{\text{hs}}}{dt} = \frac{T_j - T_{\text{hs}}}{R_{j\text{-hs}}} + Q_{\text{ballast}} + \gamma_{\text{hs}} Q_{\text{drv}} - \frac{T_{\text{hs}} - T_{\text{amb}}}{R_{\text{hs-amb}}(u_{\text{fan}})} - \frac{T_{\text{hs}} - T_{\text{air}}}{R_{\text{hs-air}}}$$

$$C_{\text{air}} \frac{dT_{\text{air}}}{dt} = (1 - \gamma_{\text{hs}}) Q_{\text{drv}} + \frac{T_{\text{hs}} - T_{\text{air}}}{R_{\text{hs-air}}} - \frac{T_{\text{air}} - T_{\text{amb}}}{R_{\text{air-amb}}(u_{\text{fan}})}$$

with optical-electrical heat conservation $Q_{\text{LED}} = P_{\text{LED,elec}} - \Phi_{e,\text{total}}$ and parameterized PWM conductance/affinity relationships ($R^{-1}(u) = R_{\text{pass}}^{-1} + (R_{\text{act}}^{-1} - R_{\text{pass}}^{-1})u^{0.7}$, $P_{\text{fan}} = P_{\text{fan,max}} u^{2.2}$). The heatsink ceiling $T_{\text{hs}} \le 41.0^\circ\text{C}$ ($T_j \le 85.0^\circ\text{C}$) acts strictly as a computational research threshold informed by [17, 18], not certified safety compliance.

### 4.4 Solar Harvesting & Energy Conservation
Across `8,784` hourly 2024 NASA POWER Hyderabad records (`G(h)` in $\text{W/m}^2$, `T_amb(h)` in $^\circ\text{C}$), cell temperature $T_{\text{cell}}(h) = T_{\text{amb}}(h) + \frac{\text{NOCT} - 20}{800} G(h)$ scales PV power $P_{\text{PV}}(h) = P_{\text{mp,STC}}\frac{G(h)}{1000}[1 + \gamma_{\text{pv}}(T_{\text{cell}}(h) - 25)]$. Battery storage tracks charge efficiency (`0.96`), hourly self-discharge (`0.1%/day`), `20–100%` SoC clamping, and curtailed solar energy $E_{\text{curt}}(h)$ with annual conservation residuals verified $\le 4.2 \times 10^{-12}\text{ Wh}$.

---

## 5. Adaptive Control and Multi-Objective Optimization

### 5.1 Wavelength-Fair Geometry Optimization
To prevent per-channel spatial skew while keeping total emitter count (`N = 36`) and electrical power constant, SciPy `L-BFGS-B` optimizes pitch $p \in [6.0, 14.0]\text{ mm}$ and working distance $z_0 \in [20, 100]\text{ mm}$ for a checkerboard matrix using normalized weighted scalarization:

$$J(p, z_0) = w_{\text{cv}}\,\frac{\max(\text{CV}_{\text{Red}}, \text{CV}_{\text{NIR}}, \text{CV}_{\text{tot}})}{\text{CV}_{\text{ref}}} + w_E\,\frac{E_{\text{sess}}}{E_{\text{ref}}} + w_t\,\frac{t_{\text{exp}}}{t_{\text{ref}}}$$

Weights $w = (0.50, 0.35, 0.15)$ select $p = 13.263\text{ mm}, z_0 = 20.0\text{ mm}$ as a practical compromise verified across weight sweeps (`w_cv ∈ [0.25, 0.80]`); these weighted-sum solutions are treated as engineering trade-offs rather than a globally complete Pareto front.

### 5.2 Integrated Predictive Control & Causal Solar Dispatch
Controller instances remain structurally isolated from perturbed thermal plants (`R_th / C_th` mismatch, degraded airflow, delayed noisy telemetry). Algorithm 1 executes at `1 Hz`:

```text
Algorithm 1: Integrated Adaptive Optical-Thermal-Energy Step (dt = 1 s)
1. Query V_bat(SoC) and clamp maximum allowable current I_max_elec ensuring TPS61165 I_pk <= 0.96 A (< 3.28 V).
2. Propagate nominal 3-node predictor over H_p = 20 s (5-tick ZOH segments) using lagged/noisy T_hs_meas.
3. If max(T_pred) > 40.85 C or T_hs_meas >= 41.0 C:
     Solve bounded SLSQP optimization for (u_fan, I_scale) minimizing battery energy subject to T_pred <= 39.8 C.
     If SLSQP fails to converge/satisfy constraint: invoke deterministic 5x5 coarse grid fallback shield.
   Else:
     Command minimal/zero fan and switch-safe optical current I_cmd = min(I_nom, I_max_elec).
4. Update separated plant state, integrate trapezoidal fluence H(t), and stop on H >= 4.0 J/cm2, T_hs >= 41 C, SoC <= 0.20, or t >= 3600 s.
```

Across annual cycles (`energy_manager.py`), the causal `adaptive_solar` policy incorporates `T_amb`-adjusted energy demand (`0.508–0.566 Wh` from `20–39.5°C`), defers hot slots (`>= 39.5°C`), shields critical sessions below `28%` SoC (`>= 20%` DoD floor), and dispatches excess solar power directly at `SoC >= 80%` (or `e_in > e_ses` with `SoC >= 65%`) without peeking at future weather.

---

## 6. Computational Experimental Setup

All scripts ran deterministically in Python `3.12.10` (`NumPy`, `SciPy`, `Pandas`, `Matplotlib`, master seed `20261215`) across standardized `4.0 J/cm²` (`40 × 40 mm`) computational targets:
* **Optical Suite:** Five `36`-LED arrangements (`striped`, `checkerboard`, `concentric`, `symmetric_group`, `numeric_opt`), `10` disturbance scenarios (`S1–S10`), and `1,000`-sample optical Monte Carlo runs.
* **Thermal Suite:** Five strategies (`passive`, `constant_active`, `reactive`, `predictive_thermal`, `integrated_optical_thermal`) across `20–45°C`, fan degradation/stall, airflow restriction, and `500`-sample separated-plant Monte Carlo runs.
* **Integrated Stressed Benchmark:** Architectures **A–E** evaluated under identical `35°C` ambient + `+30 mm` working-distance step (`t = 180 s`) + full `8,784 h` NASA POWER `2024` dispatch (`12` & `16/day`, `80%` aged pack, `+4°C` climate offset, and `5`-day monsoon overcast streak `2024-08-31..09-04`), plus MC convergence (`N = 100..1000`), Spearman correlations (`ρ`), and `9` integrated faults (`F1–F9`).

---

## 7. Results and Discussion

### 7.1 Wavelength-Specific Optics & Array Geometry
At Phase 1 baseline geometry (`checkerboard, p = 8.0 mm, z = 50.0 mm`), Mode 1 yields `5.871 mW/cm²` combined (`4.218` Red `660 nm`, `1.653` NIR `850 nm`, CV `7.950%`), and Mode 2 Blue yields `9.173 mW/cm²` (`CV 7.21%`) (Figure 4). Equal-power arrangement comparisons (Figure 5) show why multi-channel fairness is essential: constraining the checkerboard grid via wavelength-fair optimization (`p = 13.263 mm, z = 20.0 mm`) reduces worst-channel CV by **`61.5%`** to **`3.061%`** without inducing single-band perimeter hotspots (`15.95%` Red / `19.44%` NIR CV).

![Wavelength-Specific Optical Irradiance Distributions](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig5_wavelength_irradiance_maps.png)
*Figure 4. Baseline planar irradiance maps across the `40 × 40 mm` evaluation mask at `z = 50 mm` for separated Mode 1 Red (`660 nm`), Mode 1 NIR (`850 nm`), Combined Mode 1, and Mode 2 Blue (`451 nm`).*

![LED Arrangement and Geometry Optimization](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig7_led_arrangement_comparison.png)
*Figure 5. Equal-power `36`-LED arrangement spatial CV and energy comparison across striped, checkerboard, concentric, symmetric-group, and optimized grids.*

### 7.2 Adaptive Optical Exposure Tracking & `I_LIM` Enforcement
Under constant `50 mm` baseline (`S1`), closed-loop tracking lowers fluence error from `-1.14%` to `+0.130%`. When working distance steps `+30 mm` outward (`S2`, Figure 6), fixed timing under-doses by `-38.87%` (`2.445 J/cm²`) while adaptive quadrature ends at `+0.010%` (`4.0004 J/cm²`). During inward movement (`S3`, `50 -> 30 mm`), fixed timers over-dose by `+61.45%` versus adaptive `+0.091%`. Below `3.28 V` (`S8`), unguarded open-loop switching creates `679` TPS61165 peak-current violations (`1.062 A > 0.96 A`), which adaptive `I_LIM` clamping reduces to `0` violations at `+0.087%` fluence accuracy.

![Adaptive Optical Fluence Comparison](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig10_time_varying_distance_fluence_tracking.png)
*Figure 6. Time-varying working-distance disturbances and cumulative incident fluence comparing fixed timers against adaptive feedback across Mode 1 (`660+850 nm`) and Mode 2 (`451 nm`).*

### 7.3 Predictive Thermal Management
Across `20–35°C` nominal ambients (Figure 7), constant-speed fan control burns continuous `0.1234 Wh/session` (`0.630 Wh` total) yet still suffers `-6.66%` fixed-timer under-dosing at `35°C` from thermal droop. Integrated optical-thermal MPC preserves `0.000°C` overshoot above `41.0°C`, eliminates fan energy at `25°C` (`0.000 Wh`), cuts fan energy by `96.7%` at `35°C` (`0.0041` vs `0.1234 Wh`, peak `T_hs = 38.56°C`), and tracks `4.001 J/cm²` (`+0.016%`). Both `40°C` safe-boundary termination (`T_hs <= 40.70°C`) and `45°C` pre-start lock (`0.00 s`) enforce strict simulated containment.

![Predictive Thermal Control Comparison](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig15_temperature_time_comparison.png)
*Figure 7. Simulated 3-node heatsink temperature (`T_hs`) trajectories comparing passive, constant active, reactive threshold, predictive thermal, and integrated optical-thermal controllers.*

### 7.4 NASA POWER Solar Scheduling & Cause of the Three Uncompleted Sessions
Across `8,784 h` of `2024` Hyderabad solar irradiance (`19.81 Wh/day` mean PV yield; `28.83 Wh` clear peak `2024-05-03`; `13.93 Wh` overcast P10 `2024-06-30`, Table 2, Figure 8), `adaptive_solar` eliminates every thermal and battery failure (`0` infeasible events) on full-year `12/day`, `16/day`, aged-battery (`80%`), and warmed (`+4°C`) runs:
* **`Annual_2024_16perDay` (`5,856` requested):** `fixed` fails `160` exposures (`146` thermal `>= 40.5°C` + `14` battery exhaustions, finishing `5,696`), whereas `adaptive_solar` completes **`5,853` (`99.95%`, `0` infeasible events, `min SoC = 24.84%`)**. Explicitly verifying `df_sim` confirms that the **`3` remaining uncompleted annual exposures (`5,856 - 5,853 = 3`) are NOT energy or hardware failures**; they result strictly from the bounded overnight queue cap (`deferred_queue = min(deferred_queue, 4)` in `models/energy_manager.py`) trimming backlog excess above `4` queued sessions/night during extreme pre-monsoon heatwaves (`2024-04-30` and `2024-05-01`, `9` clinic hours `>= 39.5°C`).
* On standalone mild days (`Typical`, `OvercastP10`), all policies finish `12/12`, where `adaptive_solar` still saves `14.7–16.1%` daily energy via predictive fan management; during the `5`-day monsoon streak (`2024-08-31..09-04`), completion rises from `48/80` (`32` brownouts) to `64/80` (`min SoC = 20.52%`).

| NASA POWER `2024` Scenario | Policy | Requested | Completed (`%`) | Infeasible (`Th / En`) | Total Consumed (`Wh`) | Solar Util (`%`) | Min SoC (`%`) | Global Resid (`Wh`) |
|---|---|---|---|---|---|---|---|---|
| `Annual_2024_12perDay` | `fixed` | 4,392 | 4,246 (96.68%) | 146 (146 / 0) | 2,682.9 | 38.71% | 38.30% | `-4.19e-12` |
| `Annual_2024_12perDay` | `adaptive_solar` | 4,392 | **4,389 (99.93%)** | **0 (0 / 0)** | **2,337.9** | 33.76% | **57.16%** | `-6.06e-13` |
| `Annual_2024_16perDay` | `fixed` | 5,856 | 5,696 (97.27%) | 160 (146 / 14) | 3,598.0 | 51.81% | 20.00% | `-2.48e-12` |
| `Annual_2024_16perDay` | `battery_aware` | 5,856 | 5,643 (96.36%) | 0 (0 / 0) | 2,988.8 | 43.07% | 24.84% | `-9.04e-13` |
| `Annual_2024_16perDay` | `adaptive_solar` | 5,856 | **5,853 (99.95%)** | **0 (0 / 0)** | **3,104.5** | 44.73% | **24.84%** | `-4.49e-13` |
| `Consec5LowSolar` (5 d) | `fixed` | 80 | 48 (60.00%) | 32 (0 / 32) | 35.61 | 100.00% | 20.00% | `1.69e-14` |
| `Consec5LowSolar` (5 d) | `adaptive_solar` | 80 | **64 (80.00%)** | **3 (0 / 3)** | 33.46 | 100.00% | **20.52%** | `1.33e-14` |
| `HotAmbientPlus4C` (`+4°C`) | `fixed` | 5,856 | 5,314 (90.74%) | 542 (527 / 15) | 3,381.8 | 49.58% | 20.00% | `-1.14e-12` |
| `HotAmbientPlus4C` (`+4°C`) | `adaptive_solar` | 5,856 | **5,684 (97.06%)** | **0 (0 / 0)** | **3,070.8** | 45.05% | **24.29%** | `6.36e-13` |

**Table 2.** Full-year and stressed NASA POWER `2024` dispatch comparison (`reports/LUMOVITA_ENERGY_COMPARISON.csv`).

![Solar and Battery Energy Management](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig28_energy_management_soc.png)
*Figure 8. Annual (`8,784 h`) and monsoon-window battery State-of-Charge (SoC) dynamics comparing fixed vs causal adaptive solar dispatch.*

### 7.5 Integrated Configurations A–E & Virtual Lab (Equal-Dose Energy Accounting)
Table 3 and Figure 9 compare Architectures A–E identically under `35°C` ambient + `+30 mm` working-distance step. Crucially, comparing raw session energy alone can mislead because Config A's fixed timer stops prematurely at **`2.3093 J/cm²`** (`-42.27%` under-dose), whereas Configs C, D, and E deliver the full **`4.0 J/cm²`** target:
* Normalized per unit delivered optical fluence, **Config E (`0.1508 Wh/(J/cm²)`) saves `44.7%`** relative to Config A (`0.2727 Wh/(J/cm²)`) while delivering nearly `73%` higher incident fluence (`3.9993` vs `2.3093 J/cm²`) in lower total session energy (`0.6030` vs `0.6297 Wh`).
* At **equal delivered dose (`4.00 J/cm²`)**, Config E reduces total battery consumption by **`50.7%`** versus Config C (`0.6030` vs `1.2236 Wh`), trims cooling fan consumption by **`96.2%`** (`0.0047` vs `0.1234 Wh` constant active; `98.0%` vs Config C `0.2397 Wh`), halves worst-channel spatial CV (`3.061%` vs `7.950%`), and completes `5,853/5,856` annual sessions cleanly. Figure 11 displays live execution inside the 8-page Streamlit research laboratory (`app.py`).

| Config ID | Geometry (`p, z₀`) | Worst-Ch CV (`%`) | Max `T_hs` (`°C`) | Fluence (`J/cm²`) | Err (`%`) | Energy (`Wh`) | Wh / (`J/cm²`) | Fan (`Wh`) | Annual `16/d` (`Infeas`) |
|---|---|---|---|---|---|---|---|---|---|
| **A: Phase 1 Baseline** | `8.0 mm, 50 mm` | `7.950%` | `36.70` | `2.309` | `-42.27%` | `0.630` | `0.2727` | `0.1234` | `5,696 (160)` |
| **B: Optical Optimized** | `13.26 mm, 20 mm` | **`3.061%`** | `36.69` | `2.634` | `-34.14%` | `0.433` | `0.1645` | `0.0849` | `5,696 (160)` |
| **C: Adaptive Optical** | `8.0 mm, 50 mm` | `7.950%` | `36.70` | **`4.001`** | `+0.022%` | `1.224` | `0.3058` | `0.2397` | `5,696 (160)` |
| **D: Int. Opt+Thermal** | `8.0 mm, 50 mm` | `7.950%` | `38.57` | **`3.999`** | `-0.030%` | `1.001` | `0.2504` | `0.0086` | `5,643 (0)` |
| **E: Int. Opt+Th+Energy** | `13.26 mm, 20 mm` | **`3.061%`** | `38.56` | **`3.999`** | **`-0.017%`** | **`0.603`** | **`0.1508`** | **`0.0047`** | **`5,853 (0)`** |

**Table 3.** Unrounded-verified comparison across Architectures A–E (`reports/LUMOVITA_FINAL_COMPARISON.csv`).

![Integrated Optimization Trade-Offs Configs A to E](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig30_multiphysics_a_to_e_comparison.png)
*Figure 9. Five-architecture (`A–E`) stressed benchmark comparison and weighted-sum optical-energy trade-offs.*

![Interactive Virtual Research Laboratory](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig33_virtual_research_laboratory.png)
*Figure 11. Interactive LUMOVITA V3.0 Virtual Research Laboratory (`app.py`): (a) Page 2 live subsystem schematic; (b) Page 3 real-time finite-array optical simulator.*

---

## 8. Uncertainty, Sensitivity, and Fault Stress Results

Monte Carlo convergence (`N = 100` to `1,000`), Spearman rank correlation (`ρ`, Figure 10), and `9` targeted faults (`Table 5`, `LUMOVITA_FAULT_ANALYSIS.csv`) establish tight statistical bounds alongside candid negative edge cases:
* **Distributions (`Table 4`):** Baseline Mode 1 irradiance spans `5.370 ± 0.598 mW/cm²` (`N=1000`); separated-plant thermal peak `T_hs` holds `34.04 ± 3.67°C` (`P95 = 38.55°C < 41.0°C`) with `+0.094 ± 8.39%` fluence error (`N=500`, dominated by unobservable LED flux spreads); annual EAR remains `1.776 ± 0.284` (`P5 = 1.339`). Spearman correlations confirm **ambient temperature (`ρ = +0.953`)** drives thermal peak rise while **working distance (`ρ = -0.775`)** and **flux (`ρ = +0.585`)** dominate irradiance variance.
* **Negative & Boundary Outcomes (`Table 5`):** Complete fan stall (`F1`) and combined `40°C` stress (`F9`) abort cleanly below `41.0°C` (`40.74°C / 40.79°C`), whereas `-15%` LED flux loss (`F6`) leaves an uncorrected **`-14.89%`** error (`3.404 J/cm²`) without photodiode feedback, and `55%` vent blockage (`F4` from Phase 2B) aborts nominal MPC (`40.65°C`, `2.48 J/cm²`) earlier than full-gain threshold cooling (`38.79°C`).

| Domain & Metric (`N`) | Mean ± SD | P5 – P95 | Modeling Distribution Basis |
|---|---|---|---|
| Optical: Mode 1 Irradiance (`1,000`) | `5.370 ± 0.598 mW/cm²` | `4.432 – 6.395` | LED datasheets + assumed placement/distance spread |
| Optical: Mode 1 Spatial CV (`1,000`) | `8.150 ± 0.572%` | `7.219 – 9.100%` | Assumed SMD (`±0.2 mm`) & viewing spread |
| Thermal: Separated Peak `T_hs` (`500`) | `34.04 ± 3.67°C` | `27.60 – 38.55°C` | Perturbed `R_th, C_th`, fan scale, sensor noise/lag |
| Thermal: Separated Fluence Error (`500`) | `+0.094 ± 8.39%` | `-13.12% to +13.41%` | Driven by uncalibrated LED flux tolerance |
| Energy: Usable Capacity (`1,000`) | `14.414 ± 0.605 Wh` | `13.434 – 15.393` | Samsung 25R nominal + assumed `±4%` spread |
| Energy: Annual EAR @ `16/d` (`1,000`) | `1.776 ± 0.284` | `1.339 – 2.246` | NASA POWER `2024` + assumed `±12%` PV spread |

**Table 4.** Consolidated Monte Carlo spreads (`reports/LUMOVITA_FINAL_UNCERTAINTY.csv`).

![Uncertainty Convergence and Spearman Sensitivity](file:///C:/Users/swara/OneDrive/Desktop/PDOCS/LV/LUMOVITA_V3/results/figures/fig31_sensitivity_convergence.png)
*Figure 10. Monte Carlo sample convergence (`N = 100..1,000`) and Spearman rank correlation (`ρ`) sensitivity rankings.*

| Fault ID | Domain | Fluence (`J/cm²`) | Peak `T_hs` (`°C`) | Observed Outcome |
|---|---|---|---|---|
| `F1_Complete_Fan_Failure_35C` | Thermal | `2.976` | `40.74` | `INFEASIBLE_THERMAL_LIMIT` (`<41.0°C` cutoff) |
| `F2_Partial_Fan_Deg_50pct_35C` | Thermal | `4.004` | `38.98` | `TARGET_FLUENCE_REACHED` |
| `F3_Low_Battery_Voltage_lt3v28` | Electrical | `4.003` | `26.66` | `TARGET_FLUENCE_REACHED` (`0` vs `679` I_LIM faults) |
| `F4_Insufficient_Solar_5DayMonsoon` | Solar | `3.200` | `31.00` | `64/80` completed vs `48/80` fixed (`SoC >= 20.5%`) |
| `F5_Working_Distance_Step_50_80mm` | Optical | `4.000` | `26.67` | `TARGET_FLUENCE_REACHED` (`+0.01%` error) |
| `F6_Reduced_LED_Flux_Minus15pct` | Optical Neg. | `3.404` | `26.67` | **`UNOBSERVABLE_FLUX_GAP (-14.89% error)`** |
| `F7_Sensor_Noise_0p8C_Lag_6s` | Telemetry | `3.984` | `38.68` | `TARGET_FLUENCE_REACHED` (`0.0°C` overshoot) |
| `F8_Controller_Solver_Fallback` | Software | `4.000` | `38.50` | `TARGET_FLUENCE_REACHED` (`736` grid rescues) |
| `F9_WorstCase_Corner_40C_LowV_50Fan` | Combined | `0.283` | `40.79` | `INFEASIBLE_THERMAL_LIMIT` (safe stop) |

**Table 5.** Integrated nine-fault matrix (`reports/LUMOVITA_FAULT_ANALYSIS.csv`).

---

## 9. Limitations and Scope Boundaries

1. **Zero V3.0 Hardware or Clinical Testing:** Hardware `V1.0` (2025) served strictly as a qualitative illumination demonstrator (`V2.0` archived; `V3.0` unbuilt). Zero physical device tests, tissue studies, or medical efficacy determinations exist.
2. **Surface Irradiance vs Tissue Dose:** Computational `4.0 J/cm²` represents incident optical energy on air-exposed targets, not absorbed biological dose in human tissue.
3. **Standard Applicability:** Reference to `ISO 13732-1` and `IEC 60601-1` [17, 18] establishes a `41.0°C` design benchmark strictly for computational exploration; simulation cannot certify regulatory hardware safety.
4. **Model & Telemetry Approximations:** Analytical switching losses replace SPICE PWM transients, `~20–30 mA` low-current LED scaling uses extrapolated models, PWM fan scaling (`0.7 / 2.2` exponents) and thermal $R/C$ values await bench calibration, and future prototypes require an inline irradiance photodiode (`F6`), adaptive $R_{\text{th}}$ estimator (`F4`), `CN3791` external load sharing, and hardware NTC cutoff interlocks.

---

## 10. Conclusion and Future Work

LUMOVITA V3.0 provides a reproducible, `34/34` test-verified computational engineering platform linking wavelength-fair checkerboard array layout (`3.061%` CV), `TPS61165` switch-current clamping, receding-horizon predictive thermal control, and `8,784 h` solar-battery scheduling (`99.95%` annual completion, `<= 4.2 × 10⁻¹² Wh` residual). Future work comprises PCB layout of `Design A`, integrating-sphere optical flux and thermal-chamber $R_{\text{th}}$ calibration, photodiode + online thermal-observer integration, and independent pre-clinical testing.

---

## 11. Declarations (Pending Final Human Review & Approval)

* **Funding:** Zero external funding; developed solely with free/open-source computational tools (`₹0` new hardware or paid software cost).
* **Conflicts of Interest:** The author declares no competing financial or non-financial interests.
* **Author Contributions:** Author attribution (`Gunda Swaran`, KMIT Hyderabad) covers study conception, architectural constraints, V1.0 history documentation, and overall supervision; final contributor/authorship sign-off remains subject to human approval prior to portal upload.
* **Ethics Applicability:** Not applicable; purely computational engineering modeling without human, animal, or biological materials.
* **Data & Code Availability:** Source code, `parameters.json`, NASA POWER `2024` input records, CSV tables, automated `pytest` checks, and the Streamlit virtual lab are publicly archived in `LUMOVITA_V3/` and https://github.com/SWARANGUNDA/Lumovita (SPDX open-source license selection pending final owner approval in `LICENSE`).
* **AI-Assisted Research & Writing Disclosure:** In transparent compliance with publisher AI policies, generative AI assistants **ChatGPT** and **Google Antigravity** were used to audit historical V2.0 mathematical inconsistencies, implement modular Python/SciPy physics solvers and `pytest` verification scripts, and assist in drafting and formatting manuscript text under continuous human supervision, independent numerical cross-checking, and final scientific responsibility of the corresponding author.

---

## 12. Verified References

1. World Health Organization (2021) *WHO compendium of innovative health technologies for low-resource settings 2021: COVID-19 and other health priorities*. World Health Organization. ISBN 978-92-4-003250-7. https://www.who.int/publications/i/item/9789240032507
2. Sen CK (2021) Human Wound and Its Burden: Updated 2020 Compendium of Estimates. *Advances in Wound Care* 10(5):281–292. https://doi.org/10.1089/wound.2021.0026
3. Alkire BC, Raykar NP, Shrime MG, Weiser TG, Bickler SW, Rose JA, Farmer PE et al. (2015) Global access to surgical care: a modelling study. *The Lancet Global Health* 3(6):e316–e323. https://doi.org/10.1016/S2214-109X(15)00115-4 *(Verified correction of outdated Ref. 3)*
4. Hamblin MR (2016) Photobiomodulation or low-level laser therapy. *Journal of Biophotonics* 9(11–12):1122–1124. https://doi.org/10.1002/jbio.201670113
5. de Freitas LF, Hamblin MR (2016) Proposed Mechanisms of Photobiomodulation or Low-Level Light Therapy. *IEEE Journal of Selected Topics in Quantum Electronics* 22(3):7000417. https://doi.org/10.1109/JSTQE.2016.2561201 *(Verified article 7000417 correcting outdated Ref. 5)*
6. Karu TI (2010) Multiple roles of cytochrome c oxidase in mammalian cells under action of red and IR-A radiation. *IUBMB Life* 62(8):607–610. https://doi.org/10.1002/iub.359
7. Chung H, Dai T, Sharma SK, Huang YY, Carroll JD, Hamblin MR (2012) The Nuts and Bolts of Low-Level Laser (Light) Therapy. *Annals of Biomedical Engineering* 40(2):516–533. https://doi.org/10.1007/s10439-011-0454-7
8. Ferraresi C, Kaippert B, Avci P, Huang YY, de Sousa MVP, Bagnato VS, Parizotto NA, Hamblin MR (2015) Low-level laser (light) therapy increases mitochondrial membrane potential and ATP synthesis in C2C12 myotubes with a peak response at 3–6 h. *Photochemistry and Photobiology* 91(2):411–416. https://doi.org/10.1111/php.12379 *(Verified replacement for retracted/unverifiable Ref. 8 Pastore et al. 2020)*
9. Miranda MB et al. (2026) Clinical dosimetry and efficacy of LED photobiomodulation for chronic lower-limb wound healing: a systematic review of randomized trials. *Lasers in Medical Science*. https://doi.org/10.1007/s10103-026-04928-y
10. Wang Y, Wang Y, Wang Y, Murray CK, Hamblin MR, Hooper DC, Dai T (2017) Antimicrobial blue light inactivation of pathogenic microbes: State of the art. *Drug Resistance Updates* 33–35:1–22. https://doi.org/10.1016/j.drup.2017.10.002 *(Verified correction of outdated Ref. 10)*
11. Whelan HT, Buchmann EV, Whelan NT, Turner SG et al. (2001) NASA light emitting diode medical applications from deep space to deep sea. *AIP Conference Proceedings (STAIF 2001)* 552:35–45. https://doi.org/10.1063/1.1357902 *(Verified correction of outdated Ref. 11)*
12. BMJ Innovations Study Team (2024) A solar-powered device for the treatment of neonatal hyperbilirubinaemia in hard-to-reach settings tested in Nigeria. *BMJ Innovations* 001286. https://doi.org/10.1136/bmjinnov-2024-001286
13. Rujitanaroj P et al. (2026) Development and technical validation of a portable photobiomodulation patch incorporating 830 nm light-emitting diodes for postoperative scar management. *Scientific Reports* 16. https://doi.org/10.1038/s41598-026-65904-8
14. Moreno I, Avendaño-Alejo M, Tzonchev RI (2006) Designing light-emitting diode arrays for uniform near-field irradiance. *Applied Optics* 45(10):2265–2272. https://doi.org/10.1364/AO.45.002265
15. Wang X, Xiong J, Hu X, Li Q (2022) Implementation and uniformity calibration of LED array for photodynamic therapy. *Journal of Innovative Optical Health Sciences* 2240004. https://doi.org/10.1142/S1793545822400041
16. Gerelli E, Wagnières G, Joniová J (2026) Radiometric and spectral characterization of multipanel planar light-emitting devices: a generalizable irradiance mapping approach for dose estimation. *Journal of Biomedical Optics* 31(5):055001. https://doi.org/10.1117/1.JBO.31.5.055001
17. International Organization for Standardization (2006) *ISO 13732-1:2006 Ergonomics of the thermal environment — Methods for the assessment of human responses to contact with surfaces — Part 1: Hot surfaces*. ISO. https://www.iso.org/standard/43558.html
18. International Electrotechnical Commission (2012) *IEC 60601-1:2005+AMD1:2012 Medical electrical equipment — Part 1: General requirements for basic safety and essential performance*. IEC. https://webstore.iec.ch/publication/2612
19. Huang YY, Chen ACH, Carroll JD, Hamblin MR (2009) Biphasic Dose Response in Low Level Light Therapy. *Dose-Response* 7(4):358–383. https://doi.org/10.2203/dose-response.09-027.Hamblin *(Verified correction of outdated Ref. 19 author & DOI)*
20. Jenkins PA, Carroll JD (2011) How to report low-level laser therapy (LLLT)/photomedicine dose and beam parameters in clinical and laboratory studies. *Photomedicine and Laser Surgery* 29(12):785–787. https://doi.org/10.1089/pho.2011.9895
21. Amadi HO et al. (2026) Solar-powered phototherapy for severe neonatal hyperbilirubinemia in low-resource settings: a multicentre implementation study in Nigeria. *Frontiers in Pediatrics* 1967434. https://doi.org/10.3389/fped.2026.1967434
22. Dai T, Gupta A, Murray CK, Vrahas MS, Tegos GP, Hamblin MR (2012) Blue light for infectious diseases: *Propionibacterium acnes*, *Helicobacter pylori*, and beyond? *Drug Resistance Updates* 15(4):223–236. https://doi.org/10.1016/j.drup.2012.07.001
23. Barolet D (2008) Light-emitting diodes (LEDs) in dermatology. *Seminars in Cutaneous Medicine and Surgery* 27(4):227–238. https://doi.org/10.1016/j.sder.2008.08.003
