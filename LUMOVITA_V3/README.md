# LUMOVITA V3.0 — Reproducible Computational Multiphysics Research Platform

**Author:** Gunda Swaran (Department of Computer Science, Keshav Memorial Institute of Technology, Hyderabad, India; `swarangunda023@gmail.com`)  
**Scope:** Strictly computational simulation and virtual prototype study (`V3.0`). Hardware `V1.0` (2025) was a qualitative LED illumination demonstrator; `V2.0` and `V3.0` have **not** been physically manufactured or biologically/clinically tested.

---

## 1. Research Objectives & System Architecture

LUMOVITA V3.0 resolves mathematical inconsistencies audited in V2.0 (`reports/LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md` / root archive) and coordinates four physically coupled models derived from a centralized parameter registry (`config/parameters.json`, `122` documented parameters in `config/parameter_sources.csv`):
1. **Electrical Subsystem (`models/electrical.py`, `models/battery.py`):** `1S2P` Samsung `INR18650-25R` storage (`3.60 V`, `5.0 Ah`, `18.0 Wh` nominal / `14.4 Wh` usable at `80%` DoD), `DW01A` + `2x FS8205A` PCM, `TPS61165` constant-current boost converter (`0.96 A` switch ceiling below `3.28 V`), and auxiliary `5.0 V` `TPS61023` fan boost.
2. **Optical Subsystem (`models/optical.py`, `models/optical_optimizer.py`, `models/adaptive_dosimetry.py`):** Finite `6 × 6` Lambertian array modeling `660 nm` Red (`GH CSSPM1.24`), `850 nm` NIR (`SFH 4710`), and `451 nm` Blue (`GD CSSPM1.14`) across `z ∈ [20, 150] mm` with temperature-dependent radiant output droop, wavelength-fair checkerboard optimization (`CV 3.061%`), and closed-loop trapezoidal incident fluence quadrature.
3. **Predictive Thermal Subsystem (`models/thermal.py`, `models/thermal_controller.py`, `models/predictive_thermal.py`, `models/integrated_optical_thermal.py`):** Dynamic 3-node thermal ODEs (`T_j`, `T_hs`, `T_air`) enforcing energy conservation (`Q_total = P_in - Phi_e`) and constrained receding-horizon `SLSQP` + coarse-grid fallback control against separated perturbed plants.
4. **Solar & Energy Dispatch (`models/solar.py`, `models/energy_manager.py`, `models/multiphysics_optimizer.py`):** `5.0 Wp` NOCT-derated photovoltaic charging via `CN3791` (`η = 0.90`) simulated over `8,784` hourly records (`2024`) for Hyderabad (`17.3850°N, 78.4867°E`) comparing `fixed`, `battery_aware`, and `adaptive_solar` policies.
5. **Interactive Virtual Research Laboratory (`app.py`, `dashboard/`):** Dark-navy `8`-page Streamlit interface executing live computational models and displaying verified CSV/figure exports.

---

## 2. Installation & Dependency Versions

Run from inside `LUMOVITA_V3/` (cross-platform Python `3.12+` supported; zero external paid licenses or hardware required):

```bash
pip install -r requirements.txt
```

Core documented dependencies (`requirements.txt`):
* `numpy>=2.0.0`, `scipy>=1.14.0`, `pandas>=2.2.0`
* `matplotlib>=3.9.0`, `plotly>=5.20.0`, `streamlit>=1.40.0`
* `pytest>=8.0.0`, `requests>=2.31.0`, `python-docx>=1.1.0`, `reportlab>=4.2.0`, `Pillow>=10.0.0`

---

## 3. Dataset Information

* **Location:** `data/raw/` (`NASA POWER` hourly meteorological & irradiance archive, Hyderabad, India, `2024`, `8,784` hours including `ALLSKY_SFC_SW_DWN` GHI in $\text{W/m}^2$ and `T2M` ambient temperature in $^\circ\text{C}$).
* **Centralized Configuration:** `config/parameters.json` and `config/parameter_sources.csv` (evidence classes `B` datasheet through `E` engineering assumption).
* **Verified References:** `references/LUMOVITA_VERIFIED_REFERENCES.csv`.

---

## 4. Reproducible Execution Commands

From inside `LUMOVITA_V3/`:

```bash
# 1. Execute baseline physics simulations + complete automated pytest verification suite
python simulations/run_all.py

# 2. Optional: Re-generate every Phase 1–4 CSV & figure cleanly before running pytest
python simulations/run_all.py --full

# 3. Run automated verification tests directly (34 tests across 11 modules)
python -m pytest -v tests

# 4. Launch the 8-page Interactive Virtual Research Laboratory
streamlit run app.py
```

Manuscript figures (`results/figures/fig1`–`fig33`) are reproduced directly by running the Phase 1–4 scripts inside `simulations/` (deterministic master seed `20261215`). Virtual lab views reside in `assets/`.

---

## 5. Known Scientific & Engineering Limitations

1. **Purely Computational Model:** Zero physical prototype tests (`V3.0`), integrating-sphere optical measurements, or biological/clinical trials were conducted; incident fluence in air (`J/cm²`) does not represent absorbed tissue dose.
2. **Research vs Certified Safety Limits:** `T_hs <= 41.0 °C` is a computational constraint informed by ISO 13732-1 / IEC 60601-1, not hardware certification.
3. **Preserved Negative Audit Findings:** Uncalibrated `-15%` LED flux loss causes `-14.89%` under-dosing without an inline photodiode (`F6`), unmodeled `55%` vent blockage induces premature nominal MPC cutoff (`F4`), and `45°C` ambient exceeds physical feasibility (`AMB_45C`).

See `reports/LUMOVITA_MODEL_LIMITATIONS.md`, `reports/LUMOVITA_PHASE2A_LIMITATIONS.md`, and `reports/LUMOVITA_PHASE2B_LIMITATIONS.md` for full technical disclosures.

---

## 6. Citation & Licensing

* **Citation Metadata:** See `CITATION.cff` (`Gunda Swaran, LUMOVITA V3.0, 2026`).
* **License:** See `LICENSE` (*pending explicit project owner license selection prior to public release*).
