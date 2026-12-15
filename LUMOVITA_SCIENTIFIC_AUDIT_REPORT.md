# LUMOVITA V2.0 — Independent Scientific and Engineering Audit Report

**Audit Date:** December 15, 2026  
**Project Audited:** LUMOVITA (Solar-Powered Multi-Wavelength LED Photobiomodulation Device)  
**Target Directory:** `c:\Users\swara\OneDrive\Desktop\PDOCS\LV`  
**Audit Scope:** Complete historical, electrical, optical, thermal, solar-autonomy, computational reproducibility, and manuscript peer-review audit.  
**Audit Mode:** Read-only verification and independent recalculation. No existing project files were modified and no design changes were applied.

---

## 1. Executive Summary

**Overall Verdict:** **MAJOR REVISION REQUIRED (NOT READY FOR JOURNAL SUBMISSION OR HARDWARE FABRICATION)**

LUMOVITA V2.0 addresses real engineering deficiencies from the preliminary 2025 V1.0 demonstrator (eliminating the dual-TP4056 / 6-pin DPDT ground-loop short-circuit hazard and replacing lossy LM317 regulation with closed-loop boost constant-current driving). Several core mathematical calculations in the optical superposition script (`run_optical.py`) and Design B series-string power equations reproduce cleanly when isolated.

However, an independent line-by-line audit of the workspace, extracted simulation commands, figures, hardware wiring blueprints, and manuscript (`LUMOVITA_Research_Paper_Complete.md` and `LUMOVITA_Research_Paper_Final.docx`) reveals **critical electrical, numerical, reproducibility, figure-integrity, and citation failures** that will trigger desk-rejection or major rejection in a Scopus Q2 biomedical journal (*Health and Technology*):

1. **Broken Version Control Between Figures and Manuscript:** Five of the seven manuscript figures (`Figures 2, 3, 4, 5, 6, 7` plus `Figure 1` callouts) were generated from superseded parameter sets (`46.2 mW/cm²`, `36.2 °C`, `P_th = 6.2 W`, `18.5 Wh`, `11.7 W`, `6.4 V / 9.6 V`) that directly contradict the revised manuscript (`5.80 mW/cm²`, `28.7 °C`, `P_th = 2.07 W`, `18.00 Wh`, `3.79 W`, `7.00 V`).
2. **Corrupted Plot Typography:** Figures 3, 4, 5, and 6 contain broken LaTeX labels (`Boost Output Voltage ({out}$)`, `Optical Irradiance Stability ($)`, `Delivered Fluence ($) vs Time`, `Temperature (\circ)`) caused by PowerShell variable expansion during inline `python -c` execution.
3. **Power Conservation Violation & Electrical Gaps:** Design A double-counts LED electrical power (`2.23 W` instead of the KVL-consistent `1.9425 W`), yielding `2.81 W` total output on a `7.00 V × 0.350 A = 2.45 W` rail (`+ 0.07 W` sense = `2.52 W` true output). Additionally, the 5 V cooling fan is wired directly to a `3.0–4.2 V` battery rail without any 5 V boost stage, the Blue 450 nm channel (`140 mW/LED`) is physically impossible on a `350 mA` `9.6 V` driver, and `Figure 3` uses synthetic exponential/sine curves rather than a physical switching-converter simulation.
4. **Missing Source Code & Unreproducible Claims:** None of the seven figure-generation Python scripts exist inside `c:\Users\swara\OneDrive\Desktop\PDOCS\LV`; all were run ephemerally via `python -c` and recovered only from conversation logs. Furthermore, `21.25 Wh/day` (Table III), `~$45` unit cost (no itemized BOM table exists), and `EAR = 1.08–3.14` (Abstract, left over from `9.75 Wh/day`) cannot be reconciled with the manuscript's own Table III (`EAR = 1.45–2.93`).
5. **Reference Integrity Failures:** Out of 20 references, **Ref [8] (`Pastore et al., 2020`) appears fabricated/non-existent**, **Ref [10] (`Wang et al., 2017`) cites a non-matching title/journal/volume/pages**, and **Refs [3], [5], [11], [19]** contain wrong titles, pagination, co-authors, or DOIs.

### Summary Tally of Audit Classifications
* **PASS:** 8 findings
* **WARNING:** 15 findings
* **FAIL:** 24 findings
* **UNVERIFIED:** 9 findings

---

## 2. Complete Project Inventory

### 2.1 Workspace Files (`c:\Users\swara\OneDrive\Desktop\PDOCS\LV`)

| Category | Exact File Path | Size | Audit Role & Notes |
| :--- | :--- | ---: | :--- |
| **Research Manuscripts** | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Research_Paper_Complete.md` | 44,104 B | Primary Markdown source manuscript (343 lines, 6 sections, 4 tables, 20 refs). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Research_Paper_Complete.docx` | 3,166,713 B | Older Word build (open/locked in Word during latest rebuild; lacks latest Figure 2 update). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Research_Paper_Final.docx` | 3,578,172 B | Latest Word build (102 paragraphs, 5 tables, 7 embedded images). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Research_Paper_Submission_Ready.docx` | 3,578,172 B | Byte-identical duplicate of `LUMOVITA_Research_Paper_Final.docx`. |
| **Submission Cover Letters** | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Cover_Letter.md` | 4,441 B | Cover letter Markdown targeting *Health and Technology* (Springer Nature / WHO). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_Cover_Letter.docx` | 38,718 B | Formatted Word cover letter. |
| **Project Knowledge Base** | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA_SECONDARY_BRAIN.md` | 18,285 B | Internal knowledge base; contains mixed Phase 2 (`46.2 mW/cm²`, `36.2 °C`, `18.5 Wh`) and locked Phase 3 parameters. |
| **Research Figures (300 DPI)** | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\circuit_schematic_reengineered.png` | 406,383 B | Fig. 1 in `.docx`. Generated from inline `python -c` (Step 125). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\lumovita_realistic_hardware_wiring.png` | 1,237,479 B | Fig. 2 in `.docx`. Headless Edge capture of `lumovita_workbench.html`. |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\circuit_transient_simulation.png` | 355,937 B | Fig. 3 in `.docx`. Generated from inline `python -c` (Step 129). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\corrected_electrical_performance.png` | 249,928 B | Fig. 4 in `.docx`. Generated from inline `python -c` (Step 54). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\optical_dosimetry_model.png` | 679,747 B | Fig. 5 in `.docx`. Generated from inline `python -c` (Step 61). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\thermal_dissipation_model.png` | 370,128 B | Fig. 6 in `.docx`. Generated from inline `python -c` (Step 68). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\solar_energy_autonomy_model.png` | 487,490 B | Fig. 7 in `.docx`. Generated from inline `python -c` (Step 74). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\virtual_hardware_wiring_guide.png` | 614,167 B | Superseded early 2D matplotlib wiring diagram (Step 139); not embedded in final `.docx`. |
| **V1.0 Historical Docs (2025)** | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\ABSTRACT-LUMOVITA.docx` | 21,277 B | Earliest concept abstract (included 365 nm UV LEDs, 12 V battery, USB heating pad, DS18B20). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA-CIRCUIT DIAGRAM.pdf` | 228,910 B | Original AutoCAD DWG export (`LUMO[1].dwg`, timestamp `2025-04-25`) showing PLUG, Buck, M1/M2 (TP4056), Voltage Regulator, DPDT, B1/B2, Cooling Fan, Blue/Red LEDs. |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA-IMAGE.jpg` | 75,138 B | Conceptual 2025 gooseneck device illustration (non-photographic). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA-Initial Testing Report_1.docx` | 201,869 B | June 1–5, 2025 potato test report containing 2 embedded potato photos (`word/media/image1.jpeg`, `image2.png`). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\LUMOVITA-PPT.pptx` | 9,651,701 B | 14-slide 2025 student expo presentation (contains 5-day potato comparison photo `image6.jpeg`). |
| | `c:\Users\swara\OneDrive\Desktop\PDOCS\LV\paper1_lumovita.docx` | 17,349 B | September 2025 student article write-up ("From Hostel Rooms to Rural Healthcare"). |

### 2.2 Artifacts & Build/Workbench Files (`C:\Users\swara\.gemini\antigravity\brain\3afc343a-a902-4edb-b473-90dca8e7c46a`)

| Category | Exact File Path | Audit Role & Notes |
| :--- | :--- | :--- |
| **Interactive Workbench** | `...\lumovita_workbench.html` | Interactive HTML/CSS/SVG 16-wire workbench built from cropped/retouched AI-rendered component cutouts. |
| **Workbench Generator** | `...\scratch\generate_webpage_workbench.py` | Generates `lumovita_workbench.html`; also `...\scratch\prepare_components.py` and `...\scratch\render_shot.py`. |
| **Optical Script** | `...\scratch\run_optical.py` | Only standalone simulation script saved on disk; prints Design A (`5.7959 mW/cm²`) and Design B (`42.0667 mW/cm²`) stats (no plots). |
| **Document Builders** | `...\scratch\build_full_docx.py`, `...\scratch\build_paper_docx.py`, `...\scratch\make_cover_docx.py` | Python-docx assembly scripts (separate from `.md` source; note caption discrepancies). |
| **Superseded Generators** | `...\scratch\generate_complete_wiring.py`, `...\scratch\generate_realistic_hardware_wiring.py`, `...\scratch\clean_sw.py` | Older wiring image scripts; plus 7 AI-diffusion `.jpg` wire renders in brain root. |
| **Audit Extracts (Read-Only)** | `...\scratch\audit_extracted\step_*.py`, `...\scratch\audit_repro_outputs\*` | Created during this audit to inspect and reproduce ephemeral `python -c` runs without modifying workspace files. |

### 2.3 Missing Project Evidence (Inventory Gaps)
* **Missing in Workspace:** No saved `.py` simulation scripts (`corrected_electrical`, `optical_dosimetry`, `thermal_dissipation`, `solar_autonomy`, `transient`), no raw `.csv`/`.json`/`.mat` simulation output datasets, no SPICE `.asc`/`.cir` netlists, no KiCad/Altium/Eagle schematics or Gerber files, no vendor datasheet PDFs (TPS61165, CN3791, Samsung INR18650-25R, DW01A, FS8205A, SMD 3535 LEDs, 4010 fan, 5 W PV panel), no itemized BOM cost table justifying `~$45`, and no laboratory measurement logs (oscilloscope traces, spectrometer SPDs, optical power meter logs, or thermocouple logs).

---

## 3. Electrical Engineering Audit

### Finding E1 — 1S2P Battery Nominal Voltage & Energy Inconsistency
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Abstract, Section 2.1, Table I, Table III) vs. `circuit_schematic_reengineered.png`, `solar_energy_autonomy_model.png` (`step_74_0.py`), `LUMOVITA_SECONDARY_BRAIN.md`
* **Equation / Evidence:** $E_{\text{nom}} = V_{\text{nom}} \times C_{\text{pack}}$; $E_{\text{usable}} = 0.80 \times E_{\text{nom}}$.
* **Expected Result:** Samsung INR18650-25R datasheet nominal voltage is **3.60 V**, yielding $3.60\text{ V} \times 5.00\text{ Ah} = 18.00\text{ Wh}$ nominal and $14.40\text{ Wh}$ usable (80% DoD) across **all** files.
* **Actual Result:** Manuscript uses `3.60 V / 18.00 Wh / 14.40 Wh`, whereas Figure 1 (`circuit_schematic_reengineered.png`), Figure 7 (`solar_energy_autonomy_model.png` / `step_74_0.py` line 42), and `LUMOVITA_SECONDARY_BRAIN.md` use `3.70 V / 18.50 Wh / 14.80 Wh`.
* **Recommended Correction:** Standardize on `3.60 V / 18.00 Wh / 14.40 Wh` across all scripts, figures, schematics, and text.

### Finding E2 — Battery Protection (DW01A + FS8205A) Overcurrent & Design B Incompatibility
* **Classification:** `WARNING` (Design A) / `FAIL` (Design B compatibility)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 2.2, Table I, Section 3.1.2)
* **Equation / Evidence:** $I_{\text{OC}} = V_{\text{OI1}} / (2 \times R_{\text{DS(on)}})$, where DW01A typical $V_{\text{OI1}} = 150\text{ mV} \pm 30\text{ mV}$ and a single FS8205A has two series N-FETs ($R_{\text{DS(on)}} \approx 25\text{–}30\text{ m}\Omega$ per FET at $V_{\text{GS}} = 4.5\text{ V}$, i.e., $50\text{–}60\text{ m}\Omega$ total).
* **Expected Result:** A standard single-FS8205A + DW01A PCM trips around **$2.5\text{–}3.0\text{ A}$** (not `5.0 A`, which requires two FS8205A packages in parallel or $\le 30\text{ m}\Omega$ total resistance), and $R_{\text{DS(on)}}$ increases at $V_{\text{batt}} = 3.0\text{ V}$. Additionally, Design B draws **$7.20\text{ A}$**, which would trip a `5.0 A` PCM immediately.
* **Actual Result:** Table I states `FS8205A, RDS(on) < 28 mΩ` (single-FET value rather than dual-series path) and `OCP = 5.0 A` without specifying parallel MOSFETs, and Table III evaluates Design B (`7.20 A` battery draw) on the same `1S2P` PCM pack without flagging the PCM overcurrent trip.
* **Recommended Correction:** Clarify single-FET vs. dual-FET series $R_{\text{DS(on)}}$ ($50\text{–}56\text{ m}\Omega$ for one IC $\rightarrow \sim 3\text{ A}$ OCP, or two FS8205A in parallel for $\sim 5\text{ A}$ OCP), and explicitly state in Section 3.1.2/Table III that Design B (`7.20 A`) exceeds the 5.0 A PCM limit.

### Finding E3 — CN3791 MPPT Charger Architecture & Simultaneous Charge/Load Fault
* **Classification:** `WARNING` (MPPT sizing undocumented) / `FAIL` (Simultaneous Charge + Load operation)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 2.2, Table I), `lumovita_realistic_hardware_wiring.png`, `circuit_schematic_reengineered.png`
* **Equation / Evidence:** CN3791 regulates $V_{\text{MPP}} = 1.205\text{ V} \times (1 + R_3/R_4)$, sets $I_{\text{chg}} = 120\text{ mV} / R_{\text{CS}}$, and terminates CV charging when $I_{\text{chg}}$ drops to $16\%$ of full-scale ($160\text{ mA}$ for $1.0\text{ A}$). In Figure 2 (`W3`, `W5`), CN3791 `BAT OUT (+)` and `Switch 1 IN` share the identical node (`1S2P Pack [P+]`) with **no power-path / load-sharing MOSFET**.
* **Expected Result:** (1) Exact resistor values for `9.0 V` MPPT setpoint and `1.0 A` charge limit should be specified. (2) Without a power-path selector, operating the load (`0.80–1.06 A`) while solar is active prevents $I_{\text{CN3791}}$ from tapering below $160\text{ mA}$, defeating CV termination and holding cells at $4.20\text{ V}$ indefinitely (CN3791 lacks an internal safety timer).
* **Actual Result:** Manuscript provides neither MPPT divider / $R_{\text{CS}}$ values nor load-sharing analysis, and Figure 2 wires charger and load directly in parallel on `P+`.
* **Recommended Correction:** Document $R_{\text{CS}} = 0.12\ \Omega$ and MPPT resistor divider for $V_{\text{MPP}} = 9.0\text{ V}$; add a load-sharing (Ideal Diode / P-MOSFET) path or explicitly restrict use to "charge-only vs. therapy-only" non-simultaneous operation.

### Finding E4 — Design A Power Conservation Violation (Double-Counted `P_LED`)
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.1.1, Table I, Table III)
* **Equation / Evidence:** 12 parallel branches of 3S LEDs at $V_{\text{boost}} = 7.00\text{ V}$, $I_{\text{total}} = 0.350\text{ A}$ ($I_{\text{branch}} = 29.167\text{ mA}$):
  $$P_{\text{LED}} = 6(3 \times 2.10\text{ V})(0.029167\text{ A}) + 6(3 \times 1.60\text{ V})(0.029167\text{ A}) = 1.1025 + 0.8400 = \mathbf{1.9425\text{ W}}$$
  $$P_{\text{ballast}} = 6(0.70\text{ V})(0.029167\text{ A}) + 6(2.20\text{ V})(0.029167\text{ A}) = 0.1225 + 0.3850 = \mathbf{0.5075\text{ W}}$$
  By KVL, $P_{\text{LED}} + P_{\text{ballast}} = V_{\text{boost}} \cdot I_{\text{total}} = 7.00\text{ V} \times 0.350\text{ A} = \mathbf{2.4500\text{ W}}$. Including $P_{\text{sense}} = 0.350 \times 0.200 = \mathbf{0.0700\text{ W}}$, total driver output is **$2.5200\text{ W}$**; at $\eta = 88.0\%$, $P_{\text{in}} = \mathbf{2.8636\text{ W}}$ and $I_{\text{batt}} = \mathbf{0.7955\text{ A}}$ (at 3.60 V).
* **Expected Result:** $P_{\text{LED}} = 1.94\text{ W}$, $P_{\text{out}} = 2.52\text{ W}$, $P_{\text{in}} = 2.86\text{ W}$, $I_{\text{batt}} = 0.80\text{ A}$ (at 3.60 V).
* **Actual Result:** Manuscript states `P_LED = 2.23 W` (imported from $36 \times 62.0\text{ mW}$ optical-WPE table entry), then sums `2.23 + 0.51 + 0.07 = 2.81 W`, `P_in = 3.19 W`, `I_batt = 0.89 A`. Notice $2.23 + 0.51 = 2.74\text{ W} > 7.00\text{ V} \times 0.350\text{ A} = 2.45\text{ W}$, violating power conservation by $0.29\text{ W}$.
* **Recommended Correction:** Reconcile `P_LED = 1.94 W`, `P_out = 2.52 W`, `P_in = 2.86 W`, `I_batt = 0.80 A`, and propagate corrected power/thermal/runtime values through Sections 3.1, 3.3, and Table III.

### Finding E5 — TPS61165 Current-Sense Equation & Switch-Limit Margin at 3.0 V Cutoff
* **Classification:** `WARNING`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 2.3, Table I, Section 3.1.1)
* **Equation / Evidence:** $I_{\text{total}} = V_{\text{ref}} / R_{\text{sense}} = 0.200\text{ V} / 0.57\ \Omega = \mathbf{350.88\text{ mA}}$ ($\pm 2\%$ $V_{\text{ref}}$ accuracy per TI datasheet + $\pm 1\%$ resistor = $\pm 3\%$ worst-case, i.e., $340\text{–}361\text{ mA}$, not $\pm 1.2\%$). Worst-case peak inductor current occurs at **$V_{\text{in,min}} = 3.00\text{ V}$** (not $3.60\text{ V}$):
  - At $P_{\text{out}} = 2.52\text{ W}$ (true KVL), $\eta = 88\%$: $I_{\text{in,avg}} = 0.955\text{ A}$, $D = 0.633$, $\Delta I_L = 0.158\text{ A} \implies I_{\text{peak}} = \mathbf{1.034\text{ A}}$.
  - At Manuscript's $P_{\text{out}} = 2.81\text{ W}$, $V_{\text{in}} = 3.00\text{ V}$: $I_{\text{in,avg}} = 1.064\text{ A}$, $I_{\text{peak}} = \mathbf{1.144\text{ A}}$.
* **Expected Result:** Peak current must be evaluated at $V_{\text{in,min}} = 3.00\text{ V}$ (and worst-case TPS61165 minimum current limit must be verified against datasheet min/typ tolerance; TI specifies typical `1.2 A`).
* **Actual Result:** Section 3.1.1 evaluates $I_{\text{peak}} \approx 0.96\text{ A}$ only near nominal voltage ($3.60\text{ V}$) and states $\pm 1.2\%$ accuracy for $I_{\text{total}}$ without citing $V_{\text{ref}}$ $\pm 2\%$ tolerance.
* **Recommended Correction:** Evaluate $I_{\text{peak}}$ across the full $3.00\text{–}4.20\text{ V}$ input range and correct the current accuracy calculation to include both $V_{\text{ref}}$ and $R_{\text{sense}}$ tolerances.

### Finding E6 — Parallel LED String Current Sharing & Ballast Resistor Calculation
* **Classification:** `PASS` (Ballast math) / `WARNING` (Thermal & current-sharing risk)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.1.1)
* **Equation / Evidence:** $R_{\text{Red}} = (7.00 - 6.30)/0.029167 = 24.00\ \Omega$; $R_{\text{NIR}} = (7.00 - 4.80)/0.029167 = 75.43\ \Omega$ (text states $75.3\ \Omega$ using $29.2\text{ mA}$). NIR ballast loss = $2.20 / 7.00 = 31.43\%$.
* **Expected Result:** Ballast math is consistent, **but** with only $0.70\text{ V}$ headroom on Red branches vs. $2.20\text{ V}$ on NIR branches, any $-dV_f/dT$ thermal shift ($\sim -2\text{ mV/K}$ per diode $\approx -6\text{ mV/K}$ per 3S string) or $V_f$ binning variance shifts current preferentially into Red strings; plus single sense resistor provides zero per-string regulation.
* **Actual Result:** Text acknowledges passive current-sharing tolerance ($\pm 15\text{–}25\%$), though $R_{\text{NIR}} = 75.43\ \Omega$ rounds slightly differently than `75.3 Ω` (from rounded `29.2 mA`).
* **Recommended Correction:** Quantify worst-case branch current imbalance (Monte Carlo over $\pm 5\%\ V_f$ and $\Delta T_j$) or adopt active multi-channel current sinks.

### Finding E7 — Design B Series-String Power & Voltage Compatibility
* **Classification:** `PASS` (Math) / `FAIL` (Driver OVP collision)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.1.2)
* **Equation / Evidence:** 18S Red: $37.80\text{ V} \times 0.350\text{ A} = 13.23\text{ W}$; $+0.070\text{ W} = 13.30\text{ W}$; $/0.905 = 14.70\text{ W}$. 18S NIR: $28.80\text{ V} \times 0.350\text{ A} = 10.08\text{ W}$; $+0.070\text{ W} = 10.15\text{ W}$; $/0.905 = 11.22\text{ W}$. Combined $P_{\text{in}} = 25.92\text{ W}$, $I_{\text{batt}} = 7.20\text{ A}$, $I_{\text{peak,Red}} = 4.22\text{ A}$, $I_{\text{peak,NIR}} = 3.25\text{ A}$.
* **Expected Result:** Math matches Section 3.1.2 closely, and manuscript correctly classifies Design B as incompatible with TPS61165's `1.2 A` switch limit—however, **Red string output voltage (`37.80 V + 0.20 V = 38.00 V`) also directly hits TPS61165's typical `38 V` OVP shutdown threshold**, which should be flagged alongside current limit.
* **Actual Result:** Manuscript flags only the `1.20 A` switch limit, omitting the `38 V` OVP collision.
* **Recommended Correction:** Note both the `1.2 A` switch-current violation and `38 V` OVP voltage violation.

### Finding E8 — Cooling Fan 5.0 V Rail Omission (Schematic vs. Manuscript Contradiction)
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 2.4, Table I) vs. `circuit_schematic_reengineered.png`, `lumovita_realistic_hardware_wiring.png` (Wire `W7`), `lumovita_workbench.html`
* **Equation / Evidence:** Section 2.4 states the 4010 fan (`5.0 V`, `120 mA`) is *"powered from a regulated 5.0 V auxiliary rail"*.
* **Expected Result:** If a `5.0 V` regulated auxiliary rail is used, a `5.0 V` boost regulator IC must appear in the BOM (Table I), schematics (Figures 1–2), and power budget (with boost conversion efficiency $\sim 85\text{–}90\%$, raising fan battery draw from `0.60 W` to `~0.67–0.71 W`).
* **Actual Result:** **No 5.0 V boost regulator exists anywhere** in Table I, Figure 1, Figure 2, or the 16-wire schedule; `W7` connects the 5 V fan directly to the `3.0–4.2 V` switched battery rail, where a 5 V fan may stall near 3.0 V or deliver <2.5 CFM.
* **Recommended Correction:** Either add a dedicated 5 V boost converter (e.g., MT3608 / TPS61023) to the BOM, schematic, and power budget, or specify a 3.3 V / wide-input (3.0–5.0 V) fan with derated CFM.

### Finding E9 — Blue LED Channel (Mode 2) Electrical Architecture Undefined & Inconsistent
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Sections 2.4, 3.1, Table II), `lumovita_realistic_hardware_wiring.png`, `circuit_transient_simulation.png`
* **Equation / Evidence:** 36 Blue LEDs at $V_f = 3.20\text{ V}$. Figure 2 and Figure 3 label Driver 2 as `9.6 V CC @ 350 mA` ($3 \times 3.20\text{ V} = 9.60\text{ V}$, leaving **zero ballast resistor headroom**). Under 12 parallel $\times$ 3S strings at `350 mA` total, $I_{\text{LED}} = 29.17\text{ mA}$ and $P_{\text{LED,each}} = 93.3\text{ mW}$, total `3.36 W`.
* **Expected Result:** Complete string topology, ballast voltage headroom ($V_{\text{boost}} > 9.60\text{ V}$, e.g., $10.5\text{ V}$), power budget, and realistic radiant flux must be derived for Mode 2.
* **Actual Result:** Mode 2 is **completely omitted** from Section 3.1 and Table III; Figure 2 & Figure 3 show `9.6 V` (zero headroom for 3S) while Figure 3 simultaneously simulates **Mode 1 (`6.4 V`)**—which contradicts Section 3.1.1's `7.00 V`—on a single converter switching at $t = 50\text{ ms}$, contradicting the dual-driver topology in Figures 1–2.
* **Recommended Correction:** Define exact string topology, boost voltage, power draw, and optical flux for Mode 2 Blue in both Design A and Design B, and synchronize Figures 1, 2, and 3.

### Finding E10 — Conversion Efficiency & Transient Curves Are Synthetic, Not Circuit Simulations
* **Classification:** `FAIL`
* **Source File:** `corrected_electrical_performance.png` (`step_54_0.py`), `circuit_transient_simulation.png` (`step_129_0.py`), Manuscript Section 3.1 & Figure captions
* **Equation / Evidence:** `step_129_0.py` computes `V_out`, `I_led` (`+ 2.5*sin(2*pi*5*t)`), and `eff = clip((P_out / (P_out + 0.12))*100, 0, 92.5)`. `step_54_0.py` computes `eff_switching = 91.5 - 2.5*((4.2-v_batt)/1.2)**2`. Neither models inductor DCR, MOSFET $R_{\text{DS(on)}}$, gate-drive/quiescent losses, Schottky diode $V_F$, or `1.2 MHz` PWM control-loop poles/zeros.
* **Expected Result:** Efficiency and transient plots should come from a physical switching-converter loss model or SPICE transient simulation (LTspice/PSpice/PLECS/Simulink), or be explicitly labeled as idealized conceptual curves.
* **Actual Result:** `circuit_transient_simulation.png` displays a clipped flat line at **92.5%** (while its legend says `η ≈ 90.2%` and manuscript Design A uses `88.0%`) and simulates `5 kHz` synthetic ripple instead of `1.2 MHz` switching.
* **Recommended Correction:** Run an actual time-domain SPICE simulation of the TPS61165 (TI official PSpice/TINA model) or explicit analytical switching-loss equations (`P_cond + P_sw + P_ind + P_diode + P_q`) and replace Figures 3 and 4.

---

## 4. Optical Modelling Audit

### Finding O1 — Unverified Emitter Part Numbers & Radiant Power Assumptions
* **Classification:** `UNVERIFIED`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Table I, Table II, Section 3.2)
* **Equation / Evidence:** Table I lists `"Ceramic SMD 3535 Emitters"` with `18.6 mW` (Design A) and `120 / 150 / 140 mW` (Table II High-Power / Blue) without manufacturer part numbers or bins.
* **Expected Result:** Exact commercial LED part numbers (e.g., Lumileds LUXEON, Osram OSLON SSL, Cree XP-E2) and datasheet radiant flux vs. forward current curves ($I_f = 29.2\text{ mA}$ and $350\text{ mA}$) at $T_j = 25^\circ\text{C}$ and elevated $T_j$.
* **Actual Result:** No datasheet evidence exists; `18.6 mW` assumes 30% WPE from `62.0 mW` electrical input identically for both Red and NIR, whereas at $29.17\text{ mA}$, Red electrical input is $61.25\text{ mW}$ (30% $\rightarrow 18.38\text{ mW}$) and NIR electrical input is only $46.67\text{ mW}$ (30% $\rightarrow \mathbf{14.00\text{ mW}}$, not $18.6\text{ mW}$!).
* **Recommended Correction:** Select specific commercial SMD 3535 LEDs, extract real $\Phi_e(I_f)$ from datasheets, and differentiate Red vs. NIR radiant output at `29.2 mA`.

### Finding O2 — Mode 2 Blue Radiant Flux Violates Energy Conservation on 350 mA Rail
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Table II) vs. `lumovita_realistic_hardware_wiring.png`
* **Equation / Evidence:** Table II models 36 Blue LEDs at $\Phi_e = \mathbf{140.0\text{ mW/LED}}$ ($5.04\text{ W}$ total radiant power). On a `9.6 V @ 350 mA` driver (`12 × 3S`), total electrical power is $3.36\text{ W}$ ($93.3\text{ mW/LED}$).
* **Expected Result:** $\Phi_e < P_{\text{elec}}$ (typically 30–45% WPE $\implies 28\text{–}42\text{ mW/LED}$ at $29.2\text{ mA}$). Reaching `140 mW/LED` requires $\sim 310\text{–}467\text{ mW}$ electrical per diode ($\sim 11\text{–}17\text{ W}$ total LED power, incompatible with a `350 mA` `9.6 V` boost driver).
* **Actual Result:** Table II claims `43.62 mW/cm²` for Blue using `140 mW/LED` without providing a Blue driver topology capable of supplying it.
* **Recommended Correction:** Report Blue irradiance consistently for Design A (at actual `29.2 mA` branch current) and specify the external-switch high-power driver needed for `140 mW/LED`.

### Finding O3 — Lambertian Equations & Numerical Integration (`run_optical.py`)
* **Classification:** `PASS` (Equations & `run_optical.py` math) / `WARNING` (Physical idealizations)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.2, Table II), `scratch/run_optical.py`
* **Equation / Evidence:** $I(\theta) = \frac{\Phi_e}{\pi}\cos(\theta)$ for $m=1.0$ ($\theta_{1/2}=60^\circ$); $E = \sum \frac{\Phi_{e,i}}{\pi}\frac{z^2}{[(x-x_i)^2+(y-y_i)^2+z^2]^2} \times 0.1\ [\text{mW/cm}^2]$.
* **Expected Result:** Independent check of `run_optical.py` ($121 \times 121$ grid, $40 \times 40\text{ mm}$ mask, $z=50\text{ mm}$):
  - Design A (`18.6 mW/LED`): Mean `5.7959`, Max `6.5729`, Min `4.5370`, Std `0.4607`, CV `7.95%`, U `0.6903` — **exact match** with Manuscript Abstract & Table II.
  - Design B (`120/150 mW/LED`): Red Mean `18.6963`, NIR Mean `23.3704`, Mode 1 Combined Mean `42.0667`, Blue (`140 mW`) Mean `43.6247` — **exact match** with Table II.
* **Actual Result:** Math in `run_optical.py` matches Table II to 4 decimal places, **but** the model ignores LED package viewing angle deviations ($m \ne 1$ for many commercial 3535 domes, e.g., $110^\circ\text{–}130^\circ$), tissue specular/diffuse reflectance (~20–40% loss), and PCB/housing reflections.
* **Recommended Correction:** Keep the exact `run_optical.py` math, add viewing-angle sensitivity and skin reflectance caveats in Limitations, and reconcile `18.6 mW` NIR flux (Finding O1).

### Finding O4 — 6×6 LED Grid Slicing Creates Vertical Stripes, Not Checkerboard Interleaving
* **Classification:** `WARNING`
* **Source File:** `scratch/run_optical.py` (lines 7–10), `step_61_0.py` (line 55)
* **Equation / Evidence:** `gx, gy = np.meshgrid(x, y)` on a $6\times 6$ array (`N_col = 6`, even). Taking `led_pos[0::2]` and `led_pos[1::2]` puts all Red LEDs at `X = [-20, -4, +12]` mm (mean `X = -4.0 mm`) and all NIR LEDs at `X = [-12, +4, +20]` mm (mean `X = +4.0 mm`).
* **Expected Result:** Checkerboard interleaving (`(row + col) % 2 == 0`) centers both Red and NIR at `(0, 0)` mm.
* **Actual Result:** Red and NIR centroids are shifted by $8\text{ mm}$ relative to each other, artificially reducing single-channel uniformity ($U = 0.6352$) and shifting Red vs. NIR peaks off-axis.
* **Recommended Correction:** Update indexing to `(row + col) % 2` checkerboard interleaving (or document striped layout if intentional).

### Finding O5 — Figure 5 (`optical_dosimetry_model.png`) Contradicts Manuscript Table II & Abstract
* **Classification:** `FAIL`
* **Source File:** `optical_dosimetry_model.png` (`step_61_0.py`) vs. `LUMOVITA_Research_Paper_Complete.md` (Section 3.2, Table II)
* **Equation / Evidence:** `step_61_0.py` uses `120 mW / 150 mW`, `120 × 120` grid, and a **`20 × 20 mm` central mask**, printing `46.20 mW/cm²` (`1.44–3.61 min` exposure). Table II evaluates a **`40 × 40 mm` mask**, giving `5.80 mW/cm²` (`11.50–28.76 min`, Design A) and `42.07 mW/cm²` (`1.58–3.96 min`, Design B).
* **Expected Result:** Figure 5 must plot the exact same Design A (`5.80 mW/cm²`) and/or Design B (`42.07 mW/cm²`) conditions over the `40 × 40 mm` target area reported in Table II.
* **Actual Result:** Figure 5B plots `z = 50 mm (46.2 mW/cm²)` and corrupts axis/title strings (`($)`, `(/cm^2$)`).
* **Recommended Correction:** Regenerate Figure 5 from a clean standalone `.py` script matching Table II (`40 × 40 mm` mask, Design A & B) with raw-string (`r"..."`) Matplotlib labels.

### Finding O6 — Missing Separate Wavelength Outputs for Design A
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Table II, Section 3.2)
* **Equation / Evidence:** PBM dose-response differs significantly between 660 nm Red, 850 nm NIR, and 450 nm Blue (Jenkins & Carroll 2011, Ref [14]).
* **Expected Result:** Table II should report separate 660 nm Red, 850 nm NIR, combined Mode 1, and Low-Power Mode 2 Blue irradiances for Design A.
* **Actual Result:** Only combined Mode 1 (`5.80 mW/cm²`) is listed for Design A; individual Red, NIR, and Blue Low-Power channels are missing.
* **Recommended Correction:** Add separate rows for Design A Red (660 nm), Design A NIR (850 nm), and Design A Blue (450 nm) in Table II.

---

## 5. Thermal Modelling Audit

### Finding T1 — Figure 6 (`thermal_dissipation_model.png`) Contradicts Manuscript Section 3.3
* **Classification:** `FAIL`
* **Source File:** `thermal_dissipation_model.png` (`step_68_0.py`) vs. `LUMOVITA_Research_Paper_Complete.md` (Section 3.3)
* **Equation / Evidence:** `step_68_0.py` sets `P_th = 6.2 W`, producing `T_surf_active = 36.2 °C` and `T_surf_passive = 70.7 °C` (also hardcoded in `circuit_schematic_reengineered.png` as `Keeps Tsurf < 36.2°C`).
* **Expected Result:** Figure 6 must plot the manuscript's Design A (`P_th = 1.87 W` true KVL or `2.07 W` manuscript) and Design B (`P_th = 16.32 W`) thermal curves.
* **Actual Result:** Manuscript reports `28.7 °C / 40.5 °C` (Design A) and `54.4 °C / 147.4 °C` (Design B), neither of which appears in Figure 6, and Figure 6 has broken `$` LaTeX strings (`Temperature (\circ)`, `{surf}$`).
* **Recommended Correction:** Regenerate Figure 6 for Design A and Design B using reconciled $P_{\text{th}}$ values and clean labels.

### Finding T2 — Lumped Thermal Network Time-Constant & Heat-Placement Errors
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.3) and `step_68_0.py`
* **Equation / Evidence:** Section 3.3 states $\tau = R_{\theta,sa} \times C_{\text{th}}$ (`97.2 s` active, `405 s` passive), whereas `step_68_0.py` uses $\tau = (R_{\theta,jc} + R_{\text{tim}} + R_{\theta,sa}) \times C_{\text{th}}$ (`130.7 s` active, `438.5 s` passive) and applies `1 - exp(-t/tau)` to both $T_{\text{surf}}$ and $T_j$. Moreover, Design A places `P_ballast = 0.51 W` (resistor heat) and omits TPS61165 IC/inductor heat (`0.34–0.38 W` at `88%` eff) inside the enclosure, while feeding all `2.07 W` through `R_sa` alone.
* **Expected Result:** A 2-node thermal model placing $C_{\text{th}}$ at the MCPCB/heatsink node ($\tau = R_{sa} C_{\text{th}}$ for heatsink, instant $\Delta T_{j-s} = P_{\text{th,LED}}(R_{jc} + R_{\text{tim}})$), plus an internal enclosure air-temperature node accounting for ballast resistors and boost driver losses.
* **Actual Result:** Script and text disagree on $\tau$ (`130.7 s` vs `97.2 s`), ballast heat is inconsistently lumped with LED heat, and driver dissipation (`~0.34–0.38 W`) is omitted from enclosure thermal rise.
* **Recommended Correction:** Unify the thermal ODEs across script and manuscript and include driver + resistor thermal dissipation inside the enclosure.

### Finding T3 — Ambient Temperature & Fan Failure Scenarios Ignored
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 3.3)
* **Equation / Evidence:** $T_{\text{surf}} = T_{\text{amb}} + P_{\text{th}} R_{\theta,sa}$. Manuscript assumes $T_{\text{amb}} = 25.0^\circ\text{C}$ and never checks higher field ambient temperatures ($35\text{–}40^\circ\text{C}$ in rural India / disaster relief) or active fan failure.
* **Expected Result:** At $T_{\text{amb}} = 35^\circ\text{C}$ (per IEC 60601-1 ambient limits up to $40^\circ\text{C}$):
  - Design A *active* reaches $35 + 3.73 = 38.7^\circ\text{C}$ (safe margin shrinks to $2.3^\circ\text{C}$).
  - Design A *passive / fan failure* reaches $35 + 15.53 = \mathbf{50.5^\circ\text{C}}$ (exceeds $41.0^\circ\text{C}$ by $9.5^\circ\text{C}$!).
  - Design B *fan failure* reaches $35 + 122.4 = \mathbf{157.4^\circ\text{C}}$ (catastrophic LED/enclosure failure).
* **Actual Result:** Only $25.0^\circ\text{C}$ ambient is modeled, leading to an over-optimistic claim that Design A passive (`40.5 °C`) passes `< 41.0 °C`—with only a `0.5 °C` margin at `25 °C` and failure above `25.5 °C` ambient!
* **Recommended Correction:** Model $T_{\text{amb}} = 35\text{–}40^\circ\text{C}$ and single-fault fan stall (`R_sa = 7.50 K/W`), and include a hardware thermal cutoff (e.g., NTC/thermostat) in future design requirements.

### Finding T4 — Unverified `R_sa` / `C_th` / Fan Parameters & ISO 13732-1 Applicability
* **Classification:** `WARNING`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Table I, Section 3.3, Section 5.3)
* **Equation / Evidence:** Table I honestly classifies `R_sa = 1.80 / 7.50 K/W` as Evidence Class **E** (Assumed), `C_th = 54.0 J/K` corresponds to $60\text{ g}$ aluminum ($0.90\text{ J/g}\cdot\text{K}$) without specifying MCPCB dimensions/thickness, and Section 2.4 claims `2.5 CFM` for the 4010 fan despite wiring it to `3.0–4.2 V` instead of `5.0 V` (Finding E8). Regarding **ISO 13732-1:2006**: ISO 13732-1 gives burn threshold curves depending on surface material (bare metal vs. plastic) and contact duration; **IEC 60601-1 Clause 11.1** specifically governs medical electrical equipment surface temperature limits ($41^\circ\text{C}$ for $>10\text{ min}$ continuous patient contact, $43^\circ\text{C}$ for $1\text{–}10\text{ min}$).
* **Expected Result:** Accurate citation of IEC 60601-1 Clause 11.1 alongside ISO 13732-1, clear disclaimer that non-contact optical head ($z = 50\text{ mm}$) only triggers surface contact during accidental touch/handling, and zero claims of standard compliance from simulation alone. (Note: Section 3.3 includes a good disclaimer, though the Abstract should not imply verified safety.)
* **Actual Result:** Text claims Design A "satisfies the 41.0 °C threshold" under `25 °C` ambient simulation without measuring actual MCPCB surface/air temperatures or checking $40^\circ\text{C}$ ambient.
* **Recommended Correction:** Clarify IEC 60601-1 Clause 11.1 vs. ISO 13732-1, specify physical MCPCB/heatsink geometry justifying $C_{\text{th}}$ and $R_{\theta,sa}$, and replace "satisfies" with "remains below the modeled $41.0^\circ\text{C}$ criterion only at $25^\circ\text{C}$ ambient".

---

## 6. Solar and Battery Autonomy Audit

### Finding S1 — Idealized Solar Irradiance Model (`7.64 PSH/day`)
* **Classification:** `WARNING`
* **Source File:** `step_74_0.py` (`solar_energy_autonomy_model.png`), `LUMOVITA_Research_Paper_Complete.md` (Section 3.4, Table III)
* **Equation / Evidence:** `G_clear = 1000 * sin(pi * (t - 6) / 12)`. Analytical integral $\int_6^{18} 1.0\sin(\pi(t-6)/12)dt = 24/\pi = \mathbf{7.639\text{ kWh/m}^2/\text{day}}$ (Peak Sun Hours). With $T_{\text{amb}} = 28^\circ\text{C}$, $\text{NOCT} = 45^\circ\text{C}$, $\gamma = 0.004/^\circ\text{C}$, $\eta_{\text{charge}} = 0.90$, trapezoidal integration gives `30.59 Wh/day` (confirmed exact).
* **Expected Result:** Typical stationary flat-plate clear-sky daily insolation in tropical regions is **$4.5\text{–}6.0\text{ kWh/m}^2/\text{day}$**; $7.64\text{ kWh/m}^2/\text{day}$ represents an extreme idealized upper bound (equivalent to continuous dual-axis solar tracking or peak summer zenith). Also `step_74_0.py` uses `T_amb = 28 °C` vs. `25 °C` in thermal model.
* **Actual Result:** Table III labels `30.59 Wh/day` as `Peak` and `21.25 Wh/day` as `Realistic` without defining how `21.25 Wh/day` was computed.
* **Recommended Correction:** Define the exact irradiance equation/PSH source for `21.25 Wh/day` (e.g., cosine-corrected fixed horizontal plane or TMY data for Hyderabad) and justify clear-sky vs. overcast assumptions.

### Finding S2 — Abstract `EAR = 1.08–3.14` vs. Table III `EAR = 1.45–2.93` Contradiction
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Abstract line 12 vs. Table III line 245) and `step_74_0.py`
* **Equation / Evidence:**
  - `step_74_0.py` (Figure 7) assumes obsolete `P_sys = 11.7 W` and `5.0 min` session $\rightarrow E_{\text{session}} = 0.975\text{ Wh}$ ($9.75\text{ Wh}$ for 10 sessions): $10.50 / 9.75 = \mathbf{1.08}$ and $30.59 / 9.75 = \mathbf{3.14}$.
  - Table III computes Design A `11.50 min` session at `3.79 W` $\rightarrow E_{\text{session}} = 0.726\text{ Wh}$ ($7.26\text{ Wh}$ for 10 sessions): $10.50 / 7.26 = \mathbf{1.45}$ (Overcast), $21.25 / 7.26 = \mathbf{2.93}$ (Clear Realistic), and $30.59 / 7.26 = \mathbf{4.21}$ (Clear Peak).
* **Expected Result:** Abstract, Table III, and Figure 7 must use identical session power, session duration, and EAR values.
* **Actual Result:** Abstract reports `EAR = 1.08 to 3.14` (from obsolete 11.7 W / 5 min calculation in `step_74_0.py`), Table III reports `1.45 / 2.93` (using `3.79 W` which itself embeds Finding E4's power error), and Figure 7 plots `9.7 Wh` for 10 daily sessions (`14.8 Wh` battery reserve, `31.4` / `10.8` / `15.2` sessions)!
* **Recommended Correction:** Recompute session energy from the KVL-corrected Design A power (`3.46 W` without 5 V fan boost, or `~3.57 W` with 5 V fan boost) and update Abstract, Table III, and Figure 7 consistently.

### Finding S3 — Unreproducible `21.25 Wh/day` Value & Unmodeled Battery Charging Losses
* **Classification:** `UNVERIFIED` (`21.25 Wh/day`) / `WARNING` (Charging physics)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Table III), `step_74_0.py`
* **Equation / Evidence:** `step_74_0.py` computes `SoC` linearly via `cum_energy / E_batt_total`, ignoring Li-ion coulombic/charge-acceptance efficiency (~95–98% round-trip), CV-phase current tapering above ~80% SoC, PCM quiescent draw, and battery self-discharge.
* **Expected Result:** Every numeric entry in Table III (`21.25 Wh/day`) must trace to a documented script or analytical formula.
* **Actual Result:** `21.25 Wh/day` cannot be reproduced from `step_74_0.py` or any file in the project.
* **Recommended Correction:** Provide the exact script generating the `21.25 Wh/day` profile and note CV-taper approximation in Section 3.4.

---

## 7. Simulation Reproducibility Report

### 7.1 Execution Environment & Dependencies
* **Language / Runtime:** Python 3.12 (`C:\Users\swara\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe`)
* **Required Packages:** `numpy`, `matplotlib`, `python-docx`, `Pillow` (`PIL`), `pypdfium2` (for PDF inspection).
* **Execution Commands Tested (Read-Only Sandbox in `scratch/audit_repro_outputs`):**
  * `python C:\Users\swara\.gemini\antigravity\brain\3afc343a-a902-4edb-b473-90dca8e7c46a\scratch\run_optical.py` (Exit 0)
  * `python C:\Users\swara\.gemini\antigravity\brain\3afc343a-a902-4edb-b473-90dca8e7c46a\scratch\run_repro_audit.py` (executes recovered `step_54_0.py`, `step_61_0.py`, `step_68_0.py`, `step_74_0.py`, `step_125_0.py`, `step_129_0.py`, `step_139_0.py`; all Exit 0)

### 7.2 Reproducibility & Figure-to-Manuscript Parity Matrix

| Figure / Script | Saved `.py` in Workspace? | Reproduces Existing `.png`? | Matches Manuscript Values? | Audit Status | Key Discrepancy |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Fig. 1 (`circuit_schematic_reengineered.png` / `step_125_0.py`)** | No (log-only) | Yes (identical) | **No** | `FAIL` | Prints `18.5 Wh`, `46.2 mW/cm²`, `Tsurf < 36.2°C`, overlapping labels in Driver 2, no 5 V fan regulator. |
| **Fig. 2 (`lumovita_realistic_hardware_wiring.png` / `lumovita_workbench.html`)** | In `brain/scratch/` | Yes (Edge screenshot) | **No** | `FAIL` | Shows `6.4V` & `9.6V` drivers (vs `7.00V` Design A / `37.8V+28.8V` Design B); fan wired directly to battery `P+`; retouched AI images. |
| **Fig. 3 (`circuit_transient_simulation.png` / `step_129_0.py`)** | No (log-only) | Yes (identical) | **No** | `FAIL` | Synthetic `exp`/`sin` curves (not SPICE); `6.4 V / 9.6 V`; clipped at `92.5%` vs `90.2%` legend; broken `$` strings (`{out}$`, `$ mA`). |
| **Fig. 4 (`corrected_electrical_performance.png` / `step_54_0.py`)** | No (log-only) | Yes (identical) | **Partial** | `FAIL` | Synthetic efficiency & droop curves; title `(B)` broken (`($)`); LM317 eff ends at `53.3%` vs text `45.2%`. |
| **Fig. 5 (`optical_dosimetry_model.png` / `step_61_0.py`)** | No (log-only) | Yes (identical) | **No** | `FAIL` | Plots `46.20 mW/cm²` (`20×20 mm` mask) vs Table II `5.80` / `42.07 mW/cm²` (`40×40 mm` mask); broken `$` labels (`(/cm^2$)`). |
| **Fig. 6 (`thermal_dissipation_model.png` / `step_68_0.py`)** | No (log-only) | Yes (identical) | **No** | `FAIL` | Plots `P_th=6.2 W` (`36.2 °C / 70.7 °C`) vs Manuscript `2.07 W` (`28.7 °C / 40.5 °C`) & `16.32 W` (`54.4 °C / 147.4 °C`); broken `$` labels. |
| **Fig. 7 (`solar_energy_autonomy_model.png` / `step_74_0.py`)** | No (log-only) | Yes (identical) | **No** | `FAIL` | Uses `18.5 Wh`, `14.8 Wh` reserve, `11.7 W`, `0.975 Wh/sess` (`31.4/10.8/15.2` sessions) vs Table III `18.00 Wh`, `14.40 Wh`, `3.79 W`, `0.726 Wh/sess` (`19.8` sessions). |
| **`scratch/run_optical.py`** | In `brain/scratch/` | N/A (console only) | **Yes** (except NIR `18.6 mW` assumption) | `PASS` (code execution) | Console stats match Table II Design A (`5.7959`) and Design B (`42.0667`) to 4 decimals. |
| **`21.25 Wh/day` Clear-Sky Realistic** | Missing | No script found | Cannot verify | `UNVERIFIED` | Value appears in Abstract & Table III with no source script. |

### Finding R1 — Absence of Standalone Simulation Scripts & Raw Data in Repository
* **Classification:** `FAIL`
* **Source File:** `c:\Users\swara\OneDrive\Desktop\PDOCS\LV` (and Declarations: *"The numerical simulation models... are available from the corresponding author upon reasonable request"*)
* **Evidence:** Zero `.py` simulation files exist in the project workspace; six of seven figure scripts were executed via inline `python -c` commands and only `run_optical.py` exists in `brain/scratch/`.
* **Recommended Correction:** Consolidate clean, parameterized `.py` scripts (`simulate_electrical.py`, `simulate_optical.py`, `simulate_thermal.py`, `simulate_solar.py`) and exported `.csv` outputs into a `scripts/` directory inside the project.

---

## 8. Research Manuscript Audit (`LUMOVITA_Research_Paper_Complete.md` & `.docx`)

### Finding M1 — Reference Integrity Failures (Fabricated & Corrupted Citations)
* **Classification:** `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` lines 323–343 (References 1–20)
* **Evidence (Independently Verified via Web Literature Search):**
  * **Ref [8] (`Pastore, D., Greco, M., & Passarella, S., 2020`, *Lasers in Medical Science*, 35(3), 643–651):** **FABRICATED / NON-EXISTENT.** *Lasers in Medical Science* 35(3) contains a completely unrelated 2020 paper (Zaccara et al., pp. 741–749); Pastore, Greco & Passarella published mitochondrial PBM studies in 1994/2000, not 2020.
  * **Ref [10] (`Wang et al., 2017`):** Cites wrong title (*"Antimicrobial blue light inactivation of pathogenic microbes: A promising alternative to antibiotics"*), wrong journal (*Photochemistry and Photobiology*), and wrong volume/pages (`93(2), 522-533`). Actual review is **"Antimicrobial blue light inactivation of pathogenic microbes: State of the art"** in ***Drug Resistance Updates***, 33–35, 1–22 (2017).
  * **Ref [3] (`Alkire et al., 2015`):** Cites wrong title (*"Global access to surgical and trauma care: Cost and energy constraints"*). Actual title is **"Global access to surgical care: a modelling study"** (*Lancet Global Health*, 3(6), e316–e323).
  * **Ref [5] (`de Freitas & Hamblin, 2016`):** Wrong page numbers (`348-364`). Actual *IEEE JSTQE* 22(3) article number is **`7000417`**.
  * **Ref [11] (`Whelan et al., 2001`):** Conflates 2001 clinical overview title/concept with the 2003 molecular diabetic-mice study title while citing `STAIF 552(1), 35-40`. Exact bibliographic metadata of the 2001 STAIF proceedings paper must be verified before retaining.
  * **Ref [19] (`Huang et al., 2009`):** Wrong 2nd author (`Sharma, S. K.` instead of **`Chen, A. C.-H.`**) and wrong DOI (`10.2203/dose-response.09-027.Huang` instead of **`10.2203/dose-response.09-027.Hamblin`**).
  * **Refs [13, 16, 17, 18] (THOR, Celluma, BIOPTRON, Omnilux manuals):** Generic product manuals without URLs, retrieval dates, or document numbers (**`UNVERIFIED`**).
* **Recommended Correction:** Remove fabricated Ref [8] and replace with verified Pastore et al. (1994/2000) or Ferraresi et al. PBM ATP studies; fix Refs [3], [5], [10], [11], [19]; and replace generic product-manual citations [13, 16–18] with verifiable peer-reviewed papers or archived manufacturer specification URLs.

### Finding M2 — Unsupported Commercial Benchmarks & Cost Claims (`~$45`, Omnilux Price)
* **Classification:** `FAIL` (`Omnilux price` & `~$45` unsubstantiated) / `WARNING` (other device specs)
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Abstract, Section 1, Table IV)
* **Evidence:**
  * Table IV lists `Omnilux Contour > $550` (`2021` manual), whereas verified Omnilux Contour retail pricing is **$395–$430 USD**.
  * Manuscript claims LUMOVITA costs **`~$45`** in Table IV, yet **contains zero itemized BOM cost table** in Section 2 (despite `LUMOVITA_SECONDARY_BRAIN.md` referencing a BOM cost table), and does not clarify whether `$45` covers Design A only or includes MCPCB fabrication, enclosure, and dual TPS61165 boards.
  * Text claims consumer torches have `>38% Droop` (Section 1 says `"up to 40%"`, Cover Letter says `"38%"`, Table IV says `">38%"`) from an unverified `step_54_0.py` linear assumption while citing Jenkins & Carroll (2011) [14].
* **Recommended Correction:** Correct Omnilux Contour pricing with current verified citation; add a transparent itemized BOM cost table for Design A (excluding custom tooling/certification); and distinguish measured commercial specs from modeled estimates.

### Finding M3 — Overstated & Internally Contradictory Language ("Eliminates", "Guaranteeing", "Satisfies", "Data Availability")
* **Classification:** `WARNING` / `FAIL`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Contributions 1–5, Section 2.2, Section 3.1, Section 6, Declarations)
* **Evidence:**
  * Section 1 Contribution 3 & Section 6 say *"delivering the therapeutic fluence window... in 11.5 to 28.8 minutes"* and *"maintaining an Energy Autonomy Ratio of 1.08 to 3.14"* as accomplished hardware outcomes rather than **modeled numerical predictions**.
  * Section 6 item 1 states `"the platform eliminates the battery-voltage optical droop"`—whereas Design A passive ballast tolerance still leaves $\pm 15\text{–}25\%$ branch imbalance and thermal flux droop ($\sim 0.45\%/^\circ\text{C}$) is non-zero even at $28.7^\circ\text{C}$.
  * Section 5.1 states *"The physical prototype constructed during initial testing demonstrated the feasibility of handheld mechanical integration, solar charging, and multi-wavelength emission"*, which risks misleading reviewers into thinking V2.0 (CN3791 + TPS61165 + 1S2P) was the physically tested unit, whereas only **V1.0** (TP4056 + LM317 + DPDT with internal deadline wiring bypasses) was physically built in 2025.
  * Declarations claim *"numerical simulation models... are available from the corresponding author"*, but the figure scripts currently do not exist as clean files in the workspace.
  * Ref [1] & Ref [20] (WHO 2020, IEC 60601-1) + Ref [15] (ISO 13732-1) are valid standards (`PASS`), though Ref [1] needs exact WHO document title/ISBN verification (`UNVERIFIED` exact volume).
* **Recommended Correction:** Explicitly distinguish **V1.0 (2025 preliminary LED demonstrator)** from **V2.0 (unbuilt computational engineering redesign)** in Section 4.2/5.1; replace absolute hardware claims ("eliminates", "locked", "guarantees", "satisfies") with model-qualified language ("predicted under idealized model assumptions"); and fix all manuscript-to-figure discrepancies.

### Finding M4 — Unsupported Novelty Framing
* **Classification:** `WARNING`
* **Source File:** `LUMOVITA_Research_Paper_Complete.md` (Section 1, Section 4) and `LUMOVITA_SECONDARY_BRAIN.md` Section 5
* **Evidence:** Section 1 claims resolving barriers via solar-buffered CC boost LED driving, calibrated dosimetry, and thermal modeling. While `LUMOVITA_SECONDARY_BRAIN.md` claims *"first characterized off-grid platform delivering flat optical fluence"*, the manuscript itself conducts **zero literature review of existing solar-powered / battery-powered portable phototherapy or photobiomodulation devices** (e.g., solar neonatal phototherapy, portable wound PBM prototypes in IEEE/PubMed).
* **Recommended Correction:** Add a concise literature survey of existing portable/battery/solar phototherapy instruments in Section 1/Section 4 before claiming engineering novelty.

### Finding M5 — Markdown vs. `.docx` Builder Caption & Content Sync Audit
* **Classification:** `WARNING`
* **Source File:** `scratch/build_full_docx.py` vs. `LUMOVITA_Research_Paper_Complete.md`
* **Evidence:** `LUMOVITA_Research_Paper_Complete.md` contains **zero figure captions**, whereas `build_full_docx.py` inserts 7 hardcoded figure captions claiming `90.2% efficiency`, `6.4V to 9.6V`, `11.5–28.8 min`, `28.7 °C`, and `30.59 Wh/day`—which directly clash with the embedded `.png` graphics (`92.5%`, `46.2 mW/cm²`, `36.2 °C`, `38.4%–53.3%`). Also `LUMOVITA_Research_Paper_Complete.docx` (stale file locked in Word) differs from `LUMOVITA_Research_Paper_Final.docx`.
* **Recommended Correction:** Keep figure captions inside `LUMOVITA_Research_Paper_Complete.md`, synchronize every caption with newly regenerated figures, and consolidate `.docx` outputs after unlocking/removing stale files.

---

## 9. Recalculated Numerical Results Summary

| Parameter | Manuscript Value | Script Value (`step_*` / `run_optical`) | Independent Recalculation | Status |
| :--- | :--- | :--- | :--- | :--- |
| **1S2P Nominal Energy / Usable (80% DoD)** | `18.00 Wh` / `14.40 Wh` | `18.50 Wh` / `14.80 Wh` (`step_74_0`) | **`18.00 Wh` / `14.40 Wh`** (3.60 V) | `FAIL` (Doc vs. Fig) |
| **TPS61165 Bulk Current ($0.200\text{ V}/0.57\ \Omega$)** | `350.0 mA ± 1.2%` | `350.0 mA` | **`350.88 mA` ± 3%** (`340–361 mA`) | `WARNING` |
| **Design A Red / NIR Ballast Resistors** | `24.0 Ω` / `75.3 Ω` | Not in script | **`24.00 Ω` / `75.43 Ω`** | `PASS` (rounding) |
| **Design A LED Electrical Power ($P_{\text{LED}}$)** | `2.23 W` | Not in script | **`1.9425 W`** (`1.1025 W` Red + `0.8400 W` NIR) | `FAIL` |
| **Design A Driver Total Output ($P_{\text{out}}$)** | `2.81 W` | Not in script | **`2.5202 W`** (`2.4500 W` rail + `0.0702 W` sense) | `FAIL` |
| **Design A Driver Input ($\eta = 88\%$) & $I_{\text{batt}}$** | `3.19 W` / `0.89 A` | Not in script | **`2.8638 W` / `0.7955 A`** (@ 3.60 V) | `FAIL` |
| **Design A System Draw (+ 0.60 W Fan) & Runtime** | `3.79 W` / `3.80 h` (`19.8` sess) | `11.7 W` / `15.2` sess (`step_74_0`) | **`3.4638 W` / `4.16 h`** (`21.7` sess) | `FAIL` |
| **Design A Peak Inductor Current ($L=10\mu\text{H}$)** | `0.96 A` | Not in script | **`1.034 A`** (@ 3.0 V, true KVL) / **`1.144 A`** (@ 3.0 V, ms $P_{\text{out}}$) | `WARNING` |
| **Design B LED Power / Input / $I_{\text{batt}}$** | `23.31 W` / `25.92 W` / `7.20 A` | Not in script | **`23.31 W` / `25.91 W` / `7.20 A`** | `PASS` |
| **Design B Peak Inductor Currents (Red / NIR)** | `4.20 A` / `3.23 A` | Not in script | **`4.22 A` / `3.25 A`** (@ 3.60 V) | `PASS` |
| **Optical Mean Irradiance — Design A (`40×40 mm`)** | `5.80 mW/cm²` (`18.6 mW/LED`) | `5.7959 mW/cm²` (`run_optical`) | **`5.7959 mW/cm²`** (if `18.6 mW` equal) | `PASS` (math) / `FAIL` (NIR WPE) |
| **Optical Mean Irradiance — Design B (`40×40 mm`)** | `42.07 mW/cm²` (`120/150 mW`) | `42.0667 mW/cm²` (`run_optical`) | **`42.0667 mW/cm²`** (Fig 5 plots `46.20` on `20×20 mm`!) | `FAIL` (Fig 5 mismatch) |
| **Optical Exposure Time — Design A (`4–10 J/cm²`)** | `11.50–28.76 min` | `1.44–3.61 min` (`step_61_0`) | **`11.50–28.76 min`** (at `5.7959 mW/cm²`) | `FAIL` (Fig 5 mismatch) |
| **Thermal Time Constants ($\tau_{\text{act}} / \tau_{\text{pas}}$)** | `97.2 s` / `405 s` | `130.7 s` / `438.5 s` (`step_68_0`) | **`97.2 s` / `405 s`** (heatsink) vs `130.7 s` / `438.5 s` (total) | `FAIL` |
| **Thermal $T_{\text{surf}}$ Active / Passive ($25^\circ\text{C}$ amb)** | `28.7 °C` / `40.5 °C` (A); `54.4 °C` / `147.4 °C` (B) | `36.2 °C` / `70.7 °C` (`P_th=6.2 W`) | **`28.36 °C` / `39.00 °C`** (A true KVL `1.87 W`); `28.73 / 40.52` (`2.07 W`); `54.38 / 147.40` (B) | `FAIL` (Fig 6 & KVL mismatch) |
| **Daily Solar Harvest (Clear Peak / Overcast)** | `30.59` / `10.50 Wh/day` (+ `21.25`?) | `30.59` / `10.50 Wh/day` (`step_74_0`) | **`30.59` / `10.50 Wh/day`** (`21.25` unverified) | `PASS` (30.59/10.50) / `UNVERIFIED` (21.25) |
| **Energy Autonomy Ratio (EAR, 10 sess/day)** | Abstract: `1.08–3.14`; Table III: `1.45 / 2.93` | `1.08–3.14` (`9.75 Wh/day`) | **`1.45` (Overcast) / `2.93` (21.25) / `4.21` (30.59)** at `3.79 W`; **`1.58 / 4.61`** at KVL `3.46 W` | `FAIL` |

---

## 10. Missing Evidence Summary (`UNVERIFIED` Items)

1. **Vendor LED Specifications:** Exact part numbers, radiant flux vs. current curves, viewing angles ($\theta_{1/2}$), thermal resistance ($R_{\theta,jc}$), and $V_f$ binning tolerances for 660 nm, 850 nm, and 450 nm SMD 3535 emitters.
2. **Physical Switch-Mode Converter Measurements / SPICE Models:** Real TPS61165 transient startup, ripple, and efficiency across `3.0–4.2 V` input and `7.0–10.5 V` output, plus CN3791 MPPT resistor divider (`R3, R4`) and charge current-sense (`R_CS`) schematic values.
3. **Optical Power & Spatial Beam Measurements:** Spectrometer SPD (confirming $\lambda_p$ and FWHM) and optical power-meter / photodiode mapping at $z = 50\text{ mm}$ across `40 × 40 mm`.
4. **Empirical Thermal Characterization:** Multi-channel thermocouple logging of MCPCB surface, LED solder point, driver IC, and enclosure air at `25 °C` and `35–40 °C` ambient (plus fan-stall fault test and actual fan CFM at `3.0–4.2 V` vs `5.0 V`).
5. **Diurnal Insolation Source for `21.25 Wh/day` & Real MPPT Bench Data:** Weather dataset / analytical equation generating `21.25 Wh/day`, plus CN3791 charge termination verification.
6. **Itemized Bill of Materials (BOM) Costing:** Vendor quotes supporting the claimed `~$45` unit cost.
7. **Biological / Pre-Clinical Validation:** Controlled cell-culture / microbiological assays under IEC/IRB protocols (currently unperformed; V1.0 potato photos provide zero clinical evidence).

---

## 11. Prioritized Correction Plan (Await User Approval Before Execution)

### Priority 1 — Critical Scientific & Numerical Corrections (Must Fix First)
1. **Reconcile Electrical & Thermal Calculations (KVL Consistency):** Correct Design A from `P_LED = 2.23 W / P_out = 2.81 W / P_in = 3.19 W` to `P_LED = 1.94 W / P_out = 2.52 W / P_in = 2.86 W`, propagate `P_th = 1.87 W` into Section 3.3, update Design A NIR vs. Red radiant flux realistically at `29.2 mA`, and explicitly derive **Mode 2 Blue (`450 nm`)** electrical & optical numbers for both Design A and Design B.
2. **Fix Hardware Architecture Discrepancies:** Either add a `5.0 V` auxiliary boost regulator for the 4010 fan in the BOM, schematics, and power budget, OR specify a `3.0–5.0 V` low-voltage fan and drop the `"regulated 5.0 V auxiliary rail"` claim; clarify CN3791 simultaneous charge/load restriction (or add power-path MOSFET) and DW01A+FS8205A `3 A vs 5 A` OCP MOSFET pairing.
3. **Fix Optical Grid Symmetry & Solar EAR Consistency:** Decide between striped (`0::2`) vs. checkerboard (`(row+col)%2`) LED layout in `run_optical.py`; trace or replace `21.25 Wh/day`; and unify **Abstract `EAR`**, **Table III**, and **Figure 7** (`18.00 Wh`, `14.40 Wh`, `3.60 V`).

### Priority 2 — Simulation Scripts, Reproducibility & Figures
4. **Create Clean, Standalone `.py` Simulation Repository:** Save clean parameterized scripts (`simulate_electrical.py`, `simulate_optical.py`, `simulate_thermal.py`, `simulate_solar.py`) inside a `scripts/` folder in `c:\Users\swara\OneDrive\Desktop\PDOCS\LV`.
5. **Replace Synthetic Electrical Plots & Regenerate All Figures:** Replace `step_54_0.py` and `step_129_0.py` with a proper switching-loss + converter-equation model (or SPICE simulation), fix all PowerShell-corrupted `$` LaTeX strings (`r"..."`), and regenerate **Figures 1–7** so every plotted curve, schematic callout (`7.00 V`, `5.80 mW/cm²`, `28.7 °C`, `18.00 Wh`), and caption agrees 100% with the manuscript.
6. **Add Thermal Stress & Fan-Stall Analysis:** Simulate `35–40 °C` ambient and fan-failure conditions in Section 3.3 and Figure 6, and frame safety limits accurately under **IEC 60601-1 Clause 11.1** and **ISO 13732-1:2006**.

### Priority 3 — Manuscript, References & File Hygiene
7. **Purge & Repair All References:** Delete fabricated **Ref [8]** (`Pastore 2020`), fix **Refs [3, 5, 10, 11, 19]**, replace generic manuals **[13, 16–18]** with verifiable citations, correct **Omnilux Contour** pricing (`$395–$430`), and add an itemized BOM table justifying the unit cost.
8. **Clarify V1.0 vs. V2.0 Boundary & Tone Down Overclaims:** Explicitly separate the 2025 V1.0 demonstrator from the unbuilt V2.0 computational reference design in Section 1/Section 5.1, remove absolute claims ("eliminates", "guarantees", "satisfies"), and add a brief portable/solar PBM prior-art review.
9. **Sync Markdown, Builders & Clean Workspace Duplicates:** Embed all captions in `LUMOVITA_Research_Paper_Complete.md`, rebuild one canonical `.docx`, and clean duplicate `.docx` files once unlocked in Word.
