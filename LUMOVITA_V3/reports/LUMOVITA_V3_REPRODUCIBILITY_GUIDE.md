# LUMOVITA V3.0 — Computational Reproducibility Guide

**Target Framework:** `LUMOVITA_V3` (`https://github.com/SWARANGUNDA/Lumovita`, Baseline Verification Commit: `b5911df`)  
**Study Type:** Strictly computational simulation and virtual prototype framework (zero physical manufacturing or wet-lab testing).  
**License Status:** Pending explicit SPDX open-source license selection by project owner Gunda Swaran in `LICENSE` prior to public archival DOI minting.

---

## 1. Software Environment & Exact Tested Package Versions

All computational experiments, figure exports, and verification tests ran deterministically on Python `3.12.10` (`win32`, `pytest 9.1.1`) using free/open-source libraries declared in `requirements.txt`:

| Package | Minimum (`requirements.txt`) | Purpose |
|---|---|---|
| `numpy` | `>=2.0.0` | Vectorized 2D Lambertian arrays, thermal matrix operations, Monte Carlo sampling |
| `scipy` | `>=1.14.0` | `L-BFGS-B` array spacing optimization, `SLSQP` horizon MPC, `brentq` current solve, `spearmanr`, `solve_ivp` |
| `pandas` | `>=2.2.0` | NASA POWER hourly time series, multi-scenario aggregation, CSV telemetry exports |
| `matplotlib` | `>=3.9.0` | 300 DPI publication graphics (`fig1`–`fig36`) |
| `plotly` & `streamlit` | `>=5.20.0` / `>=1.40.0` | 8-page interactive virtual research laboratory (`app.py`) |
| `pytest` | `>=8.0.0` | 34 automated unit, physical conservation, convergence, and figure-parity tests |
| `python-docx` / `reportlab` / `Pillow` | `>=1.1.0` / `>=4.2.0` / `>=10.0.0` | Automated DOCX/PDF manuscript & supplementary compilation |

---

## 2. Deterministic Master Seeds & Solver Tolerances

* **Master Random Seed:** `20261215` (defined inside `config/parameters.json` -> `metadata.random_seed`; propagated across optical, thermal, integrated fault, and annual autonomy sweeps using `numpy.random.default_rng`).
* **Optical Solver Grid:** Planar target mask `40.0 × 40.0 mm` (`-20..+20 mm` in X/Y) sampled across `N = 81 × 81` (`0.75 mm` plane span resolution inside Phase 2A/3 sweeps; `N = 121 × 121` in Phase 1 convergence validation; full convergence check across `N ∈ {41, 81, 121, 241}`).
* **Optical Array Optimization:** SciPy `L-BFGS-B` (`bounds: pitch ∈ [4.5, 16.0] mm, z ∈ [20.0, 150.0] mm`, `ftol = 1e-6`, `maxiter = 40`), using normalized weighted scalarization `w = (0.50, 0.35, 0.15)` across worst-channel CV, session energy, and exposure duration proxy.
* **Dynamic Thermal Integration:** Plant dynamics integrate `C_j dT_j/dt`, `C_hs dT_hs/dt`, `C_air dT_air/dt` via explicit sub-stepped RK4 (`dt = 1.0 s`, 5 internal sub-steps) or `solve_ivp`; controller predictor propagates a causal scalar RK2 rollout over horizon `H_p = 20 s` using 5-tick zero-order hold blocks (`SLSQP`, `maxiter = 18`) with deterministic `5×5` grid fallback if optimizer feasibility stalls.

---

## 3. NASA POWER Dataset Provenance & Preprocessing

* **Source Portal:** NASA Langley Research Center Prediction Of Worldwide Energy Resource (POWER) Project (`https://power.larc.nasa.gov/`, Release 8 methodology).
* **Geographic Coordinates:** Hyderabad, India (`17.3850° N, 78.4867° E`).
* **Time Span:** Complete leap year `2024-01-01 00:00` through `2024-12-31 23:00` (`8,784` hourly records in `data/raw/`).
* **Extracted Variables & Preprocessing:** `ALLSKY_SFC_SW_DWN` ($\text{W/m}^2$ GHI), `CLRSKY_SFC_SW_DWN` ($\text{W/m}^2$), and `T2M` ($^\circ\text{C}$ 2m ambient temperature). Fill sentinels `< -900` are skipped; `G_clr` is clamped `>= 0`; MPPT wake cutoff suppresses PV harvest when $G < 20\text{ W/m}^2$.
* **Charger & Storage Efficiency Reconciliation:** Solar module DC output scales by NOCT cell temperature derating (`-0.0040 /K`) and `CN3791` buck MPPT conversion efficiency (`eta_cn3791 = 0.90`) to yield charger output `e_charge_in_wh`. Battery acceptance applies electrochemical energy retention (`eta_charge_energy = 0.96`) on top (`net PV-to-stored efficiency = 0.864`), while hourly self-discharge (`0.1%/day`) and full-pack curtailment (`SoC > 1.00`) are explicitly reconciled (`global annual residual <= 4.19e-12 Wh`).

---

## 4. Exact Execution & Verification Commands

Run inside `LUMOVITA_V3/`:

```bash
# Install exact dependencies
pip install -r requirements.txt

# 1. Execute baseline simulation + all 34 automated pytest checks (~55 s)
python simulations/run_all.py

# 2. Optional: Re-execute the complete Phase 1-4 pipeline + pytest (~2-3 min)
python simulations/run_all.py --full

# 3. Direct pytest invocation across all 11 test modules
python -m pytest -v tests

# 4. Launch 8-page Interactive Virtual Research Laboratory
streamlit run app.py
```

All complete parameter definitions (`122` records with Class B–E evidence ratings), all 34 pytest case descriptions, all fault definitions (`F1–F9`), and all supplementary visualizations (`S1–S12`) are compiled in `supplementary/LUMOVITA_V3_SUPPLEMENTARY_MATERIAL.pdf`.
