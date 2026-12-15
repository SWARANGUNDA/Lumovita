# LUMOVITA Changelog

## [3.0.0-release] — 2026-12-15 (Complete Phase 2C–8 Integration, Streamlit Virtual Lab & Publication Packaging)
### Added & Completed
- **Phase 2C Adaptive Solar Dispatch (`models/energy_manager.py`, `simulations/run_energy_management.py`, `tests/test_energy_manager.py`):** Implemented causal hourly `fixed`, `battery_aware`, and `adaptive_solar` scheduling over 8,784 h NASA POWER 2024 Hyderabad records (`annual 16/day`: `5,853/5,856` vs `5,696` fixed, zero infeasible events, conservation residual `<= 4.2e-12 Wh`, `fig28–fig29`).
- **Phase 3 Wavelength-Fair Multiphysics Optimization (`models/multiphysics_optimizer.py`, `simulations/run_integrated_optimization.py`, `tests/test_multiphysics_optimizer.py`):** Compared Architectures A–E identically at stressed `35 C + step +30 mm` (`3.061%` worst-channel CV, `-0.017%` error, `0.603 Wh`, `fig30`).
- **Phase 4 Robustness & 9-Fault Integration (`simulations/run_integrated_robustness.py`):** Added `N=100..1000` MC convergence, Spearman sensitivity (`T_amb rho=+0.953`, `z rho=-0.775`), and `F1–F9` fault matrix (`fig31–fig32`, `LUMOVITA_FINAL_UNCERTAINTY.csv`, `LUMOVITA_FAULT_ANALYSIS.csv`).
- **Phase 5 Interactive Virtual Prototype (`app.py`, `dashboard/data_bridge.py`, `assets/`):** Built 8-page dark-navy Streamlit + Plotly research laboratory with real cached physics models, deep-link `?page=` navigation, CSV download buttons, and headless captured screenshots (`fig33`).
- **Phase 6–8 Publication & Release Packaging:** Synced `references/LUMOVITA_VERIFIED_REFERENCES.csv`, passed `34/34` tests (`pytest -v tests`), compiled `LUMOVITA_V3_RESEARCH_PAPER_FINAL.md/.docx/.pdf` (all 11 figures, equal-dose disclosure, verified refs), `LUMOVITA_V3_COVER_LETTER.docx`, `supplementary/LUMOVITA_V3_SUPPLEMENTARY_MATERIAL.pdf`, `reports/LUMOVITA_V3_MANUSCRIPT_VERIFICATION_REPORT.md`, `CITATION.cff`, `LICENSE` (pending owner selection), removed superseded root V2 duplicates & draft manuscripts, updated `README.md`, `requirements.txt`, `simulations/run_all.py --full`, `LUMOVITA_V3_PORTABLE.zip`, and `reports/LUMOVITA_FINAL_PROJECT_REPORT.md`.

## [3.0.0-final] — 2026-12-15 (Solar Scheduling, Multi-Objective Opt, Virtual Lab & Manuscript Package)
### Added
- **Adaptive Solar & Battery Scheduling (`models/adaptive_solar.py` & `simulations/run_adaptive_solar.py`):** Evaluated full-year `2024` Hyderabad NASA POWER (`8,784 h`) and representative seasonal days comparing fixed vs energy-aware adaptive scheduling (`5,828` completed vs `5,696` fixed at `16/day`; zero energy brownouts and zero thermal aborts).
- **Wavelength-Fair Multi-Objective Optimization (`simulations/run_integrated_optimization.py`):** Jointly minimized worst single-channel CV (`Red`/`NIR`/`Mode1`) and session battery energy (`w=0.50` -> `3.07%` CV across channels at `(13.25 mm, 20 mm)`), comparing all 4 evolutionary architectures cleanly.
- **Consolidated Uncertainty & Literature Verification (`simulations/run_final_uncertainty.py`, `references/verified_references.csv`):** Synthesized `N=500–1000` optical, thermal, and solar-battery autonomy spreads (`fig27`) and verified additional literature DOIs (`LR06` Moreno et al. 2006, `LR07` Gerelli et al. 2026).
- **Interactive Virtual Prototype (`virtual_lab/build_virtual_lab.py` & `lumovita_virtual_lab.html`):** Standalone offline-ready HTML5 simulator driven by centralized `parameters.json` physics, live hardware SVG wiring schematic, 2D Canvas irradiance heatmap, live 3-node thermal curve, embedded research dashboard, and CSV exporter.
- **Final Verification & Publication Package:** Added `tests/test_final_integration.py` (`30/30` full pytest suite passing), `fig25–27`, `LUMOVITA_FINAL_MANUSCRIPT.md`, `LUMOVITA_FINAL_MANUSCRIPT.docx`, `COVER_LETTER.md`, `LUMOVITA_FINAL_VERIFICATION_REPORT.md`, and `LUMOVITA_FINAL_PROJECT_REPORT.md`.

---

## [3.0.0-phase2b] — 2026-12-15 (Phase 2B: Predictive Thermal Management & Integrated Optical-Thermal Control)
### Added
- **Centralized Configuration (`config/parameters.json` & `config/parameter_sources.csv`):** Appended `phase2b` parameter block (`t_hs_limit_c = 41.0`, `t_j_limit_c = 85.0`, `t_air_limit_c = 50.0`, hypothetical fan affinity/conductance exponents `2.2` and `0.7`, `prediction_horizon_s = 20.0`, `sensor_noise_temp_std_c = 0.4`, `sensor_latency_s = 3`, `mc_samples = 500`, and uncertainty spreads).
- **Enhanced Variable Cooling Thermal Model (`models/thermal.py` & `models/electrical.py`):** Added continuous PWM fan conductance interpolation (`u = 0 -> passive`, `u = 1 -> active`), TPS61023 variable fan electrical draw & enclosure loss coupling, exact steady-state solver `steady_state_variable_cooling()`, and RK4 step-level energy balance tracking `step_rk4_variable()`.
- **Thermal Control Suite (`models/thermal_controller.py`, `models/predictive_thermal.py`, `models/integrated_optical_thermal.py`):** Implemented and compared 5 strategies (`passive`, `constant_active`, `reactive`, `predictive_thermal`, `integrated_optical_thermal`) with causal telemetry delay FIFO, Gaussian thermistor noise, separated plant perturbations, two-tier horizon optimization via SciPy `SLSQP`, deterministic fallback shield (`_fallback_grid_control`), and multi-cycle / continuous / low-battery / Phase 2A 20 mm geometry test harnesses.
- **Simulations, Uncertainty & Verification:** Created `run_thermal_comparison.py` (65 scenarios), `run_thermal_faults.py` (27 fault runs incl. fan stall, degradation, restricted vents, extreme lag, optimizer fallback), `run_thermal_uncertainty.py` (horizon sweep `[5..60] s` + 500-sample parallel perturbed-plant Monte Carlo), `test_predictive_thermal.py`, `test_integrated_optical_thermal.py`, 11 high-DPI figures (`fig14`–`fig24`), `LUMOVITA_THERMAL_COMPARISON.csv`, `LUMOVITA_THERMAL_FAULT_RESULTS.csv`, `LUMOVITA_THERMAL_UNCERTAINTY.csv`, `LUMOVITA_PHASE2B_REPORT.md`, and `LUMOVITA_PHASE2B_LIMITATIONS.md`.

---

## [3.0.0-phase2a] — 2026-12-15 (Phase 2A: Adaptive Optical Dosimetry & LED Array Optimization)
### Added
- **Centralized Configuration (`config/parameters.json`):** Appended `phase2a` parameter block (`working_distance_bounds_mm = [20, 150]`, `pitch_bounds_mm = [4.5, 16.0]`, `target_fluence_research_j_cm2 = 4.0`, `max_exposure_duration_s = 3600.0`, `control_dt_s = 1.0`, `tps61165_conservative_ilim_a = 0.96`, `ctrl_min_dim_fraction = 0.20`, `mc_samples = 1000`, and 7 assumed uncertainty spreads).
- **TPS61165 `I_LIM` & Variable Operating-Point Support (`models/electrical.py`):** Added `max_tps61165_current_a()` and `evaluate_mode_at_operating_point()` enforcing guaranteed minimum switch current limit ($0.96\text{ A}$) below $3.28\text{ V}$ (Mode 1) / $3.18\text{ V}$ (Mode 2).
- **Extended Spatial Optical Superposition (`models/optical.py`):** Added `concentric` and `symmetric_wavelength` arrangements, variable pitch/working-distance/mask support, and `evaluate_configuration()`.
- **Adaptive Dosimetry Controller (`models/adaptive_dosimetry.py` & `simulations/run_adaptive_dosimetry.py`):** Coupled finite-array Lambertian optics, sub-stepped RK4 3-node thermal network, battery SoC/voltage, TPS61165 `I_LIM` current capping, `CTRL` dimming (`brentq`), trapezoidal integration, independent 660/850/451 nm fluence accounting, and infeasible target detection (`INFEASIBLE_TIMEOUT`, `INFEASIBLE_THERMAL_LIMIT`, `INFEASIBLE_BATTERY_DEPLETED`), plus negative uncalibrated-flux testing (`S6_flux_bin_minus15pct`).
- **LED Array & Pareto Optimizer (`models/optical_optimizer.py` & `simulations/run_optical_optimization.py`):** Compared `striped`, `checkerboard`, `concentric`, `symmetric_wavelength`, and `optimized` discrete arrangements under identical 36-LED/electrical constraints, swept pitch (`4.5..16 mm`) and distance (`20..150 mm`), and solved SciPy `L-BFGS-B` multi-objective Pareto trade-offs (`CV%` vs session battery energy).
- **Monte Carlo Uncertainty (`simulations/run_optical_uncertainty.py`):** Ran 1,000-sample propagation (`seed = 20261215`) using assumed datasheet/manufacturing spread distributions; exported percentile intervals (`[2.5%, 97.5%]`, `[5%, 95%]`) and Pearson sensitivity rankings.
- **Verification & Deliverables:** Added 9 automated tests (`tests/test_adaptive_dosimetry.py`, `tests/test_optical_optimizer.py` -> 20/20 passed), 9 publication-quality 300 DPI figures (`fig5`–`fig13`), `reports/LUMOVITA_OPTICAL_COMPARISON.csv`, `reports/LUMOVITA_OPTIMIZATION_RESULTS.csv`, `reports/LUMOVITA_UNCERTAINTY_RESULTS.csv`, `reports/LUMOVITA_PHASE2A_REPORT.md`, and `reports/LUMOVITA_PHASE2A_LIMITATIONS.md`.

---

## [3.0.0-phase1] — 2026-12-15 (Phase 1: Scientific Correction & Reproducible Foundation)
### Added
- Created isolated `LUMOVITA_V3/` project architecture (`config/`, `models/`, `simulations/`, `data/`, `results/`, `references/`, `tests/`, `manuscript/`, `reports/`).
- Froze and archived superseded V2.0 files into `LUMOVITA_V2_ARCHIVE/` with SHA-256 manifest without deleting or altering V1.0 or V2.0 originals.
- Built centralized Single Source of Truth (`config/parameters.json` and `config/parameter_sources.csv`, 105 parameter records with units, sources, evidence classes, and uncertainty bounds).
- Grounded all LED and IC models in verified commercial datasheets: ams OSRAM `GH CSSPM1.24` (660 nm), `SFH 4710` (850 nm), `GD CSSPM1.14` (451 nm), TI `TPS61165`, TI `TPS61023` (added 5.0 V aux boost for cooling fan), Consonance `CN3791`, Samsung `INR18650-25R`, and `DW01A` + `2x FS8205A`.
- Downloaded real historical 2024 hourly/daily solar irradiance & 2m ambient temperature data for Hyderabad (`17.385 N, 78.487 E`) from NASA POWER (`data/raw/`).
- Implemented modular physics solvers (`battery.py`, `electrical.py`, `optical.py`, `thermal.py`, `solar.py`) and automated `pytest` verification suite (`tests/test_*.py`).
- Generated reproducible baseline CSV datasets, 300 DPI figures (`results/figures/`), and Phase 1 deliverables (`reports/`).

### Corrected (Superseding V2.0 Findings)
- **Electrical:** Fixed Design A double-counted LED power (`2.23 W` -> KVL-exact `1.64 W` LED / `0.68 W` ballast / `2.39 W` total boost output at `6.60 V`), replaced synthetic efficiency/transient curves with physics-based analytical boost loss modeling across `3.00-4.20 V`, added `TPS61023` 5.0 V fan boost rail, redesigned Mode 2 Blue (`18 x 2S` @ `6.20 V`) within TPS61165 switch-current limits, clarified non-simultaneous CN3791 load-sharing boundary, and marked Design B (`18S`) explicitly infeasible.
- **Optical:** Fixed `6x6` array layout from skewed vertical stripes (`0::2`) to symmetric checkerboard (`(r+c)%2`), ensured strict energy conservation ($\Phi_e < P_{\text{elec}}$), computed separate 660 nm, 850 nm, Mode 1, and 451 nm outputs across `40 x 40 mm` mask, verified grid convergence (`N = 41..241`), and separated incident surface irradiance from absorbed tissue dose.
- **Thermal:** Replaced single-RC heuristic with coupled 3-node ODE model ($T_j, T_{\text{hs}}, T_{\text{air}}$) solved via `scipy.integrate.solve_ivp`, incorporating ballast/driver/boost losses, `40 C` hot-field ambient stress, and `t = 15 min` fan-stall fault scenarios; removed unverified ISO/IEC safety compliance claims.
- **Solar:** Replaced synthetic sinusoidal curve (`30.59 Wh/day`) and unreproducible `21.25 Wh/day` claim with full-year 2024 NASA POWER Hyderabad simulation including curtailment when battery reaches 100% SoC, charge acceptance efficiency, and hourly conservation verification.
- **References:** Removed fabricated `Pastore et al. (2020)` [R08_OLD], excluded unverifiable commercial manuals [R13, R16-R18], fixed corrupted metadata in [R01, R03, R05, R10, R11, R19], and added 5 verified prior-art/dosimetry literature review citations (`LR01-LR05`).

### Superseded V2.0 Results (Do Not Use)
- Superseded values: `18.5 Wh / 14.8 Wh` battery, `P_LED = 2.23 W / P_out = 2.81 W / P_in = 3.19 W`, `46.20 mW/cm2` (Fig 5 `20x20 mm` mask) and `5.80 mW/cm2` (equal unverified `18.6 mW` Red/NIR), `P_th = 6.2 W` (`36.2 C`) in Fig 6, `11.7 W` / `9.75 Wh/day` (`EAR = 1.08-3.14`), and `21.25 Wh/day` clear-sky value.

---

## [2.0.0] — 2026-11-12 (Archived in `LUMOVITA_V2_ARCHIVE/`)
- Unbuilt conceptual redesign (1S2P + CN3791 + TPS61165 + 4010 fan) and draft manuscript/figures.

## [1.0.0] — 2025-04 to 2025-09 (Preserved in parent folder)
- Preliminary physical student expo demonstrator (TP4056, DPDT, LM317, foam-board enclosure, 5-day potato test, 3rd place KMIT Expo).
