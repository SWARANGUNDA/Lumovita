# LUMOVITA V3.0 — Final Consolidated Project Report

**Author / Principal Investigator:** Gunda Swaran (`swarangunda023@gmail.com`)  
**Affiliation:** Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, Telangana, India  
**Status:** Phases 0 through 8 Executed & Verified (Strictly Computational Simulation Study; Pending Independent Human Review & License Selection)

---

## 1. Executive Summary

LUMOVITA V3.0 resolves the engineering, optical, thermal, solar, reproducibility, and citation errors audited in the unbuilt V2.0 concept (`LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md`) and establishes an audited, strictly simulation-based multiphysics framework for solar-powered multi-wavelength LED (`660 nm` Red, `850 nm` NIR, `451 nm` Blue) research. Grounded in `122` traceable parameters (`config/parameters.json`), manufacturer datasheets, and `8,784` hourly meteorological records (`2024`, Hyderabad, NASA POWER), the integrated framework (`Config E`) lowers stressed worst-channel optical non-uniformity from `7.95%` to `3.061%`, cuts `+30 mm` working-distance / `35°C` ambient incident fluence error from `-42.27%` to `-0.017%`, reduces active cooling fan draw per session by `96.7%` at `35°C`, eliminates low-voltage (`<3.28 V`) `TPS61165` switch-current violations (`679 -> 0`), and achieves `99.95%` (`5,853/5,856`) simulated annual dispatch completion (`0` infeasible events) at `₹0` additional hardware or software expenditure. Zero physical prototypes (`V3.0`) were fabricated, and zero biological or clinical claims are made.

---

## 2. Completed Phase-Wise Checklist

| Phase | Scope & Deliverables | Status |
|---|---|---|
| **Phase 0** | Scientific & Engineering Audit (`LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md`); V1.0 & `LUMOVITA_V2_ARCHIVE/` preserved | **COMPLETE** |
| **Phase 1** | Single Source of Truth (`105+ -> 122` parameters), corrected electrical/optical/3-node thermal/NASA POWER baseline (`11/11` baseline tests) | **COMPLETE** |
| **Phase 2A** | Finite-array Lambertian model (`20–150 mm`), adaptive trapezoidal fluence controller, SciPy array optimizer, `1,000`-sample optical MC (`20/20` tests) | **COMPLETE** |
| **Phase 2B** | Variable-PWM 3-node thermal ODE, receding-horizon `SLSQP` + coarse fallback MPC, `N=500` separated-plant MC, fault matrix (`28/28` tests) | **COMPLETE** |
| **Phase 2C** | Hourly `fixed` vs `battery_aware` vs `adaptive_solar` scheduler across `8` scenarios over `8,784 h` NASA POWER (`<= 4.2e-12 Wh` conservation) | **COMPLETE** |
| **Phase 3** | Wavelength-fair checkerboard multiphysics optimizer & `5`-architecture stressed benchmark (`Configs A–E`) | **COMPLETE** |
| **Phase 4** | MC sample convergence (`N=100..1000`), Spearman sensitivity (`ρ`), and `9`-fault matrix (`F1–F9`) | **COMPLETE** |
| **Phase 5** | Dark-navy `8`-page Interactive Streamlit Virtual Research Laboratory (`app.py`, `dashboard/data_bridge.py`, verified runtime & screenshots) | **COMPLETE** |
| **Phase 6** | Full `34/34` `pytest` verification (`0` failures/skips), literature comparison (`LR01–LR07`), synced `LUMOVITA_VERIFIED_REFERENCES.csv` | **COMPLETE** |
| **Phase 7** | Manuscript (`MD/DOCX/PDF`, `10` main figures), `LUMOVITA_COVER_LETTER.docx`, `LUMOVITA_SUPPLEMENTARY_MATERIAL.pdf`, `LUMOVITA_JOURNAL_SELECTION.md` | **COMPLETE** |
| **Phase 8** | Updated `README.md`, `requirements.txt`, `CHANGELOG.md`, `simulations/run_all.py --full`, `CITATION.cff`, `LICENSE` (owner-pending), portable ZIP, final report | **COMPLETE** |

---

## 3. Final Project Architecture

The repository inside `LUMOVITA_V3/` separates physics solvers (`models/`), batch experiment drivers (`simulations/`), centralized configuration (`config/`), meteorological datasets (`data/raw/`), generated datasets and 33 publication PNGs (`results/`, `reports/`), Streamlit dashboard views (`app.py`, `dashboard/`, `assets/`), automated verification tests (`tests/`), verified bibliography (`references/`), manuscript (`manuscript/`), and supplementary bundle (`supplementary/`), while keeping `V1.0` files and `LUMOVITA_V2_ARCHIVE/` untouched in parent folders. Codebase scans confirmed zero hardcoded local `C:\Users\` paths or secrets inside source/config files.

---

## 4. Implemented Features

1. **Electrical & Storage Physics:** `1S2P INR18650-25R` pack (`18.0 Wh` nominal / `14.4 Wh` usable at `80%` DoD), `DW01A + 2x FS8205A` PCM (`5.357 A`), switching-loss `TPS61165` driver model enforcing guaranteed `I_LIM = 0.96 A` below `3.28 V` (`Mode 1`) / `3.18 V` (`Mode 2`), auxiliary `5.0 V` `TPS61023` fan boost (`0.652 W`), and infeasible `Design B` reference flagging.
2. **Multi-Wavelength Optics & Adaptive Dosimetry:** Continuous `20–150 mm` finite `6 × 6` Lambertian array separating `660 nm` Red, `850 nm` NIR, and `451 nm` Blue channels with temperature droop, distance feedback, trapezoidal fluence quadrature (`4.0 J/cm²` research target), and wavelength-fair checkerboard SciPy optimization.
3. **Predictive Thermal & Integrated Control:** Coupled 3-node thermal solver (`T_j, T_hs, T_air`) comparing `passive`, `constant_active`, `reactive`, `predictive_thermal`, and `integrated_optical_thermal` with separated perturbed plants, FIFO sensor lag (`3–6 s`), thermistor noise (`0.4–0.8°C`), constrained `SLSQP` horizon (`Hp = 20 s`), and `5×5` grid fallback safety shield.
4. **Solar Energy Dispatch & Virtual Laboratory:** Causal hourly `fixed`, `battery_aware`, and `adaptive_solar` policies tracking solar curtailment and battery reserve across `8,784 h` NASA POWER `2024` records, exposed interactively via an `8`-page dark-navy Streamlit app (`app.py`) with CSV exports.

---

## 5. Mathematical Models

* **Electrical Boost Envelope:** Duty $D = 1 - \eta_{\text{nom}} V_{\text{bat}} / V_{\text{rail}}$, inductor ripple $\Delta I_L = V_{\text{bat}} D / (f_{\text{sw}} L)$, and peak switch limit $I_{\text{pk}} = I_{\text{out}}/(1 - D) + \Delta I_L/2 \le 0.96\text{ A}$.
* **Lambertian Optical Superposition:** Radiance order $m = -\ln 2 / \ln(\cos\theta_{1/2})$ summed over $k \in S_\lambda$, integrated by discrete $1\text{ Hz}$ trapezoidal quadrature $H(t_N) = \sum \frac{10^{-3}}{2}(\bar{E}_{n-1} + \bar{E}_n)\Delta t$.
* **Three-Node Thermal ODEs:** Coupled capacitances $(C_j, C_{\text{hs}}, C_{\text{air}})$ driven by heat identity $Q_{\text{total}} = P_{\text{in,total}} - \Phi_{e,\text{total}}$ and parameterized PWM cooling conductance $R^{-1}(u_{\text{fan}}) = R_{\text{pass}}^{-1} + (R_{\text{act}}^{-1} - R_{\text{pass}}^{-1})u_{\text{fan}}^{0.7}$.
* **Photovoltaic & Battery Balance:** NOCT cell temperature derating ($\gamma_{\text{pv}} = -0.0040\text{ K}^{-1}$) feeding hourly SoC balance clamping $\text{SoC} \in [0.20, 1.00]$ with explicit curtailment $E_{\text{curt}}$ accounting.

---

## 6. Final Quantitative Results (Key Metrics)

* **Phase 1 Baseline (`checkerboard, p = 8.0 mm, z = 50.0 mm`):** Mode 1 mean irradiance `5.871 mW/cm²` (`4.218` Red + `1.653` NIR, CV `7.95%`), Mode 2 Blue `9.173 mW/cm²` (`CV 7.21%`), `11.36 min` for `4.0 J/cm²`, `0.637 Wh/session`, `4.28 h` runtime (`22.6` sessions/charge).
* **Integrated Stressed Benchmark (`35°C + +30 mm step @ 180 s + 8,784 h @ 16/day`):** `Config E` delivers `3.999 J/cm²` (`-0.017%` error), `3.061%` worst-channel CV, `38.56°C` max `T_hs` (`<41.0°C`), `0.603 Wh` total session energy (`0.0047 Wh` fan), `13.43 min` duration, and `5,853/5,856` (`99.95%`, `0` infeasible) annual completion.
* **Consolidated Uncertainty:** Optical Mode 1 irradiance `5.370 ± 0.598 mW/cm²` (`P5–P95: 4.432–6.395`); separated-plant thermal peak `34.04 ± 3.67°C` (`P95 = 38.55°C`) with `+0.094 ± 8.39%` fluence error; annual EAR `1.776 ± 0.284` (`P5 = 1.339`).

---

## 7. Baseline Comparisons & 8. Optimization Improvements

1. **Geometry & Wavelength Fairness:** Over Phase 1 baseline (`7.95%` CV), fair checkerboard optimization (`p = 13.26 mm, z = 20.0 mm`) cuts worst-channel CV by `61.5%` to `3.061%`, eliminating the `15.95%` Red / `19.44%` NIR distortion found in unconstrained combined-flux `z = 20 mm` layouts.
2. **Fluence & Switch-Current Control:** Under `+30 mm` step disturbance (`S2`), adaptive tracking shrinks error from `-38.87%` to `+0.010%`; below `3.28 V` (`S8`), active `I_LIM` clamping cuts switch limit violations from `679` to `0` (`+0.087%` fluence error).
3. **Thermal Energy & Solar Dispatch:** At `35°C`, MPC cuts fan energy by `96.7%` vs constant active (`0.0041` vs `0.1234 Wh`); under `5`-day monsoon drought (`2024-08-31..09-04`), `adaptive_solar` raises completion from `48/80` (`32` brownouts) to `64/80` (`0` exhaustion stops, `min SoC = 20.52%`); under `+4°C` annual warming, infeasible events fall from `542` to `0`.

---

## 9. Preserved Negative Results

1. **Uncalibrated LED Flux Drop (`F6_Reduced_LED_Flux_Minus15pct`):** `-15%` radiant droop yields `-14.89%` under-dosing (`3.404` vs `4.000 J/cm²`) because distance and thermal feedback cannot observe inline flux without a photodiode.
2. **Unmodeled Airflow Blockage (`F4_restricted_vent_45pct_35C`):** Severe `55%` restriction triggers earlier safety pre-abort in non-adaptive nominal MPC (`40.65°C`, `2.48 J/cm²`) than reactive threshold cooling (`38.79°C`, `3.65 J/cm²`).
3. **Extreme Ambient Infeasibility (`AMB_45C` & `F9_WorstCase_Corner`):** Operation at `45°C` exceeds the `41.0°C` cap pre-start (`0.0 s` lock); triple stress (`40°C`, `<3.28 V`, `50%` fan) safely stops at `40.79°C` (`0.283 J/cm²`).

---

## 10. Automated Verification Test Results

Executed post-final-edit inside `LUMOVITA_V3/`:
* **Command:** `python -m pytest -v tests --tb=short`
* **Outcome:** **`34 passed, 0 failed, 0 skipped`** in **`55.12 s`** (`test_electrical`, `test_optical`, `test_thermal`, `test_energy`, `test_adaptive_dosimetry`, `test_optical_optimizer`, `test_predictive_thermal`, `test_integrated_optical_thermal`, `test_energy_manager`, `test_multiphysics_optimizer`, `test_final_integration`).

---

## 11. Research Novelty Assessment

LUMOVITA V3.0 does **not** claim to be the first solar phototherapy device (`Amadi et al. 2026`; `BMJ Innovations 2024`) or first Lambertian LED optimizer (`Moreno et al. 2006`; `Gerelli et al. 2026`). Its defensible computational novelty lies in **coupled multiphysics co-design**: discovering and eliminating wavelength-channel distortion at close distance, enforcing boost converter `I_LIM` ceilings inside optical dosimetry quadrature, coordinating separated-plant receding-horizon thermal MPC, and coupling daily thermal energy shifts into full-year real solar curtailment dispatch.

---

## 12. Known Limitations

See `reports/LUMOVITA_MODEL_LIMITATIONS.md` (strict computational-only scope; zero clinical/biological efficacy; incident surface fluence vs absorbed tissue dose; `41.0°C` research cap vs certified ISO/IEC lab tests; analytical switching loss vs SPICE transients; Category E fan PWM scaling & thermal resistance assumptions requiring physical bench calibration).

---

## 13. Virtual Laboratory Screenshots

Verified clean headless captures on port `8509–8512` (zero Streamlit runtime exceptions across all 8 pages via `AppTest`):
* `LUMOVITA_V3/assets/dashboard_page2_device.png` (Interactive Coupled Subsystem SVG Schematic)
* `LUMOVITA_V3/assets/dashboard_page3_optical.png` (Interactive 660/850/451 nm Irradiance Heatmap & Metrics)
* `LUMOVITA_V3/assets/dashboard_page6_integrated.png` (Integrated Closed-Loop Simulator)
* `LUMOVITA_V3/assets/dashboard_page7_results.png` (Offline CSV & Comparison Explorer)
* Composite Manuscript Figure: `LUMOVITA_V3/results/figures/fig33_virtual_research_laboratory.png`

---

## 14. Manuscript Status & 15. Journal Shortlist

* **Manuscript:** Complete audited V3 draft compiled in Markdown, DOCX (`3.29 MB`, 11 figures), and PDF (`1.74 MB`), supported by `LUMOVITA_V3_COVER_LETTER.docx` and `LUMOVITA_V3_SUPPLEMENTARY_MATERIAL.pdf` (`4.17 MB`). **Not automatically submitted.**
* **Shortlist (`reports/LUMOVITA_JOURNAL_SELECTION.md`):**
  1. *Health and Technology* (Springer Nature / WHO & IUPESM — Scopus Q2, Hybrid, `₹0 / $0` mandatory APC via subscription route) — **Primary recommendation**.
  2. *Medical & Biological Engineering & Computing (MBEC)* (Springer Nature — Scopus Q2 / SCIE, Hybrid zero-mandatory-APC route).
  3. *Biomedical Engineering Letters* (Springer Nature — Scopus Q2 / SCIE, Hybrid zero-mandatory-APC route; higher risk of hardware validation requests).

---

## 16. Reproduction Instructions & 17. Execution Times

```bash
cd LUMOVITA_V3
pip install -r requirements.txt
python simulations/run_all.py          # Baseline + 34 pytest checks (~55-60 s)
python simulations/run_all.py --full   # Full Phase 1-4 pipeline + pytest (~2-3 min)
streamlit run app.py                   # Interactive 8-page virtual laboratory
```

Observed phase execution timings recorded during generation: Phase 2C energy sweep `4.22 s`; Phase 3 multiphysics optimization `11.92 s`; Phase 4 robustness & 9-fault matrix `1.09 s`; full post-edit 34-test `pytest` suite `55.12 s`.

---

## 18. Complete Key Deliverable Paths

* **Code & Config:** `LUMOVITA_V3/app.py`, `LUMOVITA_V3/dashboard/data_bridge.py`, `LUMOVITA_V3/config/parameters.json`, `LUMOVITA_V3/config/parameter_sources.csv`, `LUMOVITA_V3/models/*.py`, `LUMOVITA_V3/simulations/*.py`, `LUMOVITA_V3/tests/*.py`
* **Manuscript & Supplementary:** `LUMOVITA_V3/manuscript/LUMOVITA_V3_RESEARCH_PAPER_FINAL.{md,docx,pdf}`, `LUMOVITA_V3/manuscript/LUMOVITA_V3_COVER_LETTER.docx`, `LUMOVITA_V3/manuscript/LUMOVITA_JOURNAL_SELECTION.md`, `LUMOVITA_V3/supplementary/LUMOVITA_V3_SUPPLEMENTARY_MATERIAL.pdf`
* **Verification & Final Reports:** `LUMOVITA_V3/reports/LUMOVITA_FINAL_VERIFICATION_REPORT.md`, `LUMOVITA_V3/reports/LUMOVITA_V3_MANUSCRIPT_VERIFICATION_REPORT.md`, `LUMOVITA_V3/reports/LUMOVITA_FINAL_PROJECT_REPORT.md`, `LUMOVITA_V3/reports/LUMOVITA_MODEL_LIMITATIONS.md`, `LUMOVITA_V3/references/LUMOVITA_VERIFIED_REFERENCES.csv`
* **Release Packaging:** `LUMOVITA_V3/README.md`, `LUMOVITA_V3/requirements.txt`, `LUMOVITA_V3/CHANGELOG.md`, `LUMOVITA_V3/CITATION.cff`, `LUMOVITA_V3/LICENSE`, and portable bundle `../LUMOVITA_V3_PORTABLE.zip`

---

## 19. Remaining Blockers

1. **Software License Selection:** `LUMOVITA_V3/LICENSE` awaits explicit owner approval of an SPDX open-source license (e.g., MIT or Apache-2.0) before public GitHub upload.
2. **Physical & Pre-Clinical Validation:** Optical flux calibration, bench thermocouple curves, online $R_{\text{th}}$ estimator hardware tests, and external photodiode integration remain future physical work beyond the `₹0` computational mandate.

---

## 20. Final Human-Review Checklist

* [ ] Review `manuscript/LUMOVITA_V3_RESEARCH_PAPER_FINAL.pdf` and verify author affiliation, email (`swarangunda023@gmail.com`), and figure formatting.
* [ ] Confirm preferred SPDX license (`MIT` / `Apache-2.0` / etc.) to finalize `LICENSE`.
* [ ] Verify current publisher portal rules (double-anonymous vs single-blind, AI disclosure wording, ONOS/Hybrid track selection) at *Health and Technology* prior to manual upload.
* [ ] Test interactive workflows locally using `streamlit run app.py` and verify `LUMOVITA_V3_PORTABLE.zip`.
