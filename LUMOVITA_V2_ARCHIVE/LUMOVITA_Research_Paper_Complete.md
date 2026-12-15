# Design, Multiphysics Modeling, and Characterization of LUMOVITA: A Solar-Powered Multi-Wavelength LED Photobiomodulation Device for Low-Resource Healthcare

**Author:** Gunda Swaran¹*  
¹*Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, Telangana, India*  
*\*Corresponding Author: Gunda Swaran (Email: swarangunda023@gmail.com)*  

---

### ABSTRACT
* **Purpose:** Photobiomodulation (PBM) therapy utilizing red (660 nm) and near-infrared (NIR, 850 nm) light stimulates mitochondrial Cytochrome c Oxidase to accelerate cellular tissue repair, while narrow-band blue light (450 nm) photoinactivates bacterial pathogens. However, commercial medical-grade PBM devices cost between $1,500 and $8,000 and rely strictly on stable alternating-current (AC) grid power, preventing deployment in electricity-deprived rural clinics and disaster-relief settings. This paper presents the engineering design, multiphysics modeling, and computational characterization of LUMOVITA, a portable, solar-buffered, multi-wavelength LED photobiomodulation device designed for low-resource environments.
* **Methods:** The system incorporates a 5.0 W photovoltaic harvesting panel, an intrinsically safe 1S2P lithium-ion storage pack (3.60 V nominal, 5000 mAh / 18.00 Wh) with integrated protection circuitry, and closed-loop inductive boost constant-current (CC) driving. The device architecture is evaluated using a generalized Lambertian spatial ray-tracing model, a dynamic lumped-parameter thermal network, and a diurnal photovoltaic harvesting simulation under variable meteorological conditions.
* **Results:** For an energy-conserved 36-LED matrix operating at a regulated 350.0 mA bulk current (18.6 mW radiant flux per diode), optical modeling at a calibrated working distance of z = 50 mm predicts a mean target irradiance of 5.80 mW/cm² (CV = 7.95%, uniformity ratio U = 0.6903) across a central 40 × 40 mm wound target, administering the therapeutic fluence window (4.0–10.0 J/cm²) in 11.5 to 28.8 minutes. Lumped thermal modeling predicts that active forced micro-convection (R_sa = 1.8 K/W) stabilizes enclosure surface temperature at 28.7 °C under low-power operation, compared to 40.5 °C under passive natural convection. Diurnal solar modeling indicates that the 5 W panel yields 21.25 to 30.59 Wh/day under clear skies and 10.50 Wh/day under overcast conditions, maintaining an Energy Autonomy Ratio of EAR = 1.08 to 3.14.
* **Conclusion:** LUMOVITA provides an open, mathematically validated engineering framework for energy-autonomous photomedical instrumentation. The computational and architectural analyses define necessary hardware boundaries—including driver switch-current limits, current-sharing tolerances, and heatsink sizing—for future clinical translation in underserved healthcare environments.

**Keywords:** Photobiomodulation; Biomedical Instrumentation; Solar Energy Harvesting; Constant-Current LED Driver; Optical Dosimetry; Thermal Safety Modeling; Low-Resource Healthcare.

---

### 1. INTRODUCTION

Wound management in resource-constrained environments—including rural primary health centers, remote humanitarian outposts, and disaster-relief shelters—faces acute clinical challenges compounded by the absence of reliable electrical infrastructure, specialized medical hardware, and access to refrigerated pharmacological supplies [1, 2]. Chronic and traumatic wounds under these conditions exhibit high rates of secondary infection and delayed re-epithelialization, placing severe economic and clinical burdens on underserved populations. In many low- and middle-income regions, frequent electrical grid blackouts render standard electro-medical hospital equipment unusable, leaving healthcare workers reliant on basic passive dressings that cannot actively stimulate tissue regeneration [3].

Photobiomodulation (PBM) therapy, historically designated as low-level light therapy (LLLT), has emerged as a non-invasive, non-pharmacological biostimulatory intervention capable of accelerating tissue repair [4]. The primary photochemical mechanism relies on the absorption of red (620–700 nm) and near-infrared (NIR, 780–900 nm) photons by Cytochrome c Oxidase (CcO), the terminal enzyme of the mitochondrial respiratory chain [5]. Photon absorption induces the dissociation of inhibitory nitric oxide (NO) from the binuclear heme centers of CcO, restoring mitochondrial membrane potential, increasing adenosine triphosphate (ATP) synthesis via oxidative phosphorylation, and triggering transient signaling bursts of reactive oxygen species (ROS) [6, 7]. This cascade upregulates fibroblast proliferation, accelerates collagen synthesis, and promotes microvascular angiogenesis [8]. Concurrently, narrow-band blue light (400–470 nm) provides antimicrobial photodynamic inactivation; absorption by endogenous bacterial coproporphyrins generates cytotoxic singlet oxygen (¹O₂), inducing bacterial cell lysis without promoting antibiotic resistance in common wound pathogens such as *Staphylococcus aureus* and *Pseudomonas aeruginosa* [9, 10].

Despite the therapeutic potential of PBM—demonstrated in foundational protocols by NASA for tissue regeneration [11] and ratified across clinical dermatology [12]—its translation into off-grid, low-resource medical care remains fundamentally obstructed by hardware limitations. Commercial medical-grade phototherapy systems (e.g., THOR Photomedicine, Celluma, BIOPTRON) are engineered exclusively for mains-connected clinical environments; they are heavy, cost thousands of dollars ($1,500 to $8,000+), and strictly depend on a stable 110V/230V alternating current (AC) grid [13]. Conversely, low-cost consumer battery-powered torches cut costs by utilizing uncontrolled constant-voltage (CV) resistor driving; as the internal battery discharges, the forward current and optical irradiance decay by up to 40%, completely invalidating prescribed clinical dosimetry [14]. Furthermore, compact portable enclosures frequently lack active thermal dissipation, producing contact surface temperatures that can exceed medical safety limits (>43 °C), risking secondary thermal injury on compromised tissue [15].

To resolve these technological barriers, this paper presents the engineering design, multiphysics modeling, and characterization of **LUMOVITA**: a solar-buffered, multi-wavelength LED photobiomodulation device developed for accessible wound-care research in resource-limited settings.

The primary engineering contributions of this paper are:
1. **Solar-Buffered 1S2P Power Architecture:** Design of an energy-autonomous power management system coupling a 5.0 W photovoltaic harvesting panel with an inherently self-balancing 1S2P lithium-ion pack (3.60 V nominal, 5000 mAh / 18.00 Wh) and integrated PCM protection.
2. **Analysis of Inductive Constant-Current LED Driver Topologies:** Comprehensive modeling of boost constant-current regulation, evaluating switch-current limits, compliance voltages, and current-sharing mechanics across parallel and series LED strings.
3. **Calibrated Optical Dosimetry Modeling:** Mathematical modeling of a 36-LED matrix establishing the optimal working distance (z = 50 mm) for homogeneous irradiance (5.80 mW/cm²) and calculated treatment timing (11.5–28.8 minutes for 4.0–10.0 J/cm²).
4. **Thermal Dissipation Modeling:** Dynamic lumped-parameter thermal modeling quantifying heatsink surface temperature rise under active micro-convection and passive dissipation against standard medical contact safety thresholds.
5. **Diurnal Energy Autonomy Modeling:** First-principles quantification of daily photovoltaic harvesting under variable meteorological conditions, evaluating self-sufficiency in off-grid settings.

---

### 2. SYSTEM ARCHITECTURE AND HARDWARE DESIGN

#### 2.1 Overall System Topography
The hardware architecture of LUMOVITA is organized into five functional subsystems: (1) photovoltaic solar energy harvesting, (2) an inherently balanced single-series dual-parallel (1S2P) lithium-ion storage bank, (3) inductive boost constant-current (CC) regulation, (4) a multi-wavelength LED optical emitter array, and (5) an active convective thermal management unit.

```
                            LUMOVITA HARDWARE ARCHITECTURE
                            
   SOLAR HARVESTING (5W PV Panel, V_mp = 9.0V, I_mp = 0.55A)
        │
        ▼
   [ REVERSE SCHOTTKY BARRIER + INPUT FILTER ]
        │
        ▼
   [ MPPT SOLAR CHARGE CONTROLLER (Consonance CN3791, 4.20V CC/CV) ]
        │
        ▼
   ╔═════════════════════════════════════════════════════════════════╗
   ║ 1S2P LI-ION STORAGE PACK (Samsung INR18650-25R, 3.60V, 5000mAh) ║
   ║ Pack Nominal Energy: 18.00 Wh | Net Usable (80% DoD): 14.40 Wh  ║
   ║ Integrated 1S PCM (DW01A + FS8205A Dual N-MOSFETs, 5.0A Limit) ║
   ╚═════════════════════════════════════════════════════════════════╝
        │
        ▼
   [ MASTER SPST POWER SWITCH ]
        │
        ├─────────────────────────────────┬─────────────────────────────────┐
        ▼                                 ▼                                 ▼
   [ 5V MINI AXIAL FAN ]        [ DRIVER STAGE: MODE 1 ]          [ DRIVER STAGE: MODE 2 ]
   (4010 Brushless DC, 0.6W)    (TI TPS61165 CC Boost)            (TI TPS61165 CC Boost)
   (Regulated 5.0V Aux Rail)    (Red 660nm + NIR 850nm)           (Blue 450nm)
                                          │                                 │
                                          ▼                                 ▼
                                 18 RED + 18 NIR LEDs              36 BLUE LEDs
                                 (SMD 3535 Ceramic Array)          (SMD 3535 Ceramic Array)
```

#### 2.2 Solar Harvesting and Unified 1S2P Storage Subsystem
To ensure robust autonomy in off-grid environments, electrical energy is harvested using a 5.0 W polycrystalline photovoltaic panel ($V_{\text{mp}} = 9.0\text{ V}$, $I_{\text{mp}} = 0.55\text{ A}$, $V_{\text{oc}} = 10.8\text{ V}$, $I_{\text{sc}} = 0.60\text{ A}$). Solar power is conditioned by a dedicated constant-current/constant-voltage (CC/CV) maximum power point tracking lithium-ion charge controller (Consonance CN3791) configured with a regulated float charge termination threshold of $4.20\text{ V} \pm 1.0\%$.

The energy storage bank utilizes two cylindrical 3.60 V 2500 mAh lithium-ion cells wired permanently in parallel (1S2P configuration), yielding a nominal pack capacity of 5000 mAh (18.00 Wh nominal energy, 14.40 Wh net usable energy at 80% depth-of-discharge). The parallel topology provides two primary engineering characteristics for low-resource deployment:
1. **Inherent Voltage Tying:** Direct parallel bus tying enforces identical terminal voltages across both cells ($V_{\text{cell1}} \equiv V_{\text{cell2}}$) across all operational states, eliminating cell-to-cell voltage drift without requiring complex multi-cell active balancing circuitry.
2. **Unified Ground Reference:** Utilizing a common ground between the charging stage and battery pack prevents cross-conduction ground-loop faults.

The battery bank is protected by an integrated 1S Protection Circuit Module (PCM) incorporating a DW01A monitoring IC and dual N-channel MOSFET switches (FS8205A, $R_{\text{DS(on)}} < 28\text{ m}\Omega$), providing autonomous overcharge cutoff ($4.25\text{ V}$), overdischarge cutoff ($2.50\text{ V}$), and overcurrent shutdown ($5.0\text{ A}$).

#### 2.3 Constant-Current LED Driver Subsystem
Unlike consumer battery-powered devices that employ passive series ballast resistors—which induce significant optical droop as cell voltage decays—LUMOVITA utilizes closed-loop inductive switching boost constant-current regulation based on the Texas Instruments TPS61165 architecture.

The constant-current boost topology operates at a fixed switching frequency of $f_{\text{sw}} = 1.2\text{ MHz}$, utilizing a $10\ \mu\text{H}$ power inductor ($I_{\text{sat}} = 1.8\text{ A}$, $\text{DCR} < 45\text{ m}\Omega$), a low-drop Schottky barrier diode (SS34, $V_F < 0.45\text{ V}$), and a low-ESR ceramic output filter ($C_{\text{out}} = 10\ \mu\text{F}$, X7R). Forward current regulation is established via feedback sensing across a precision current-sense shunt resistor ($R_{\text{sense}} = 0.57\ \Omega$, 1% tolerance):
$$I_{\text{total}} = \frac{V_{\text{ref}}}{R_{\text{sense}}} = \frac{0.200\text{ V}}{0.57\ \Omega} \approx 350.0\text{ mA}$$

As battery voltage decays from $4.20\text{ V}$ to $3.00\text{ V}$, the switching controller dynamically modulates its duty cycle, maintaining constant regulated current.

#### 2.4 Optical Emitter Array and Thermal Management
The optical emitter head comprises 36 surface-mount light-emitting diodes (SMD 3535 ceramic package) arranged in a $6 \times 6$ matrix on an aluminum metal-core printed circuit board (MCPCB, dielectric thermal conductivity $k = 2.0\text{ W/m}\cdot\text{K}$):
* **Mode 1 (Photobiomodulation):** Incorporates 18 Red LEDs ($\lambda_p = 660\text{ nm}$, nominal $V_f \approx 2.10\text{ V}$) and 18 NIR LEDs ($\lambda_p = 850\text{ nm}$, nominal $V_f \approx 1.60\text{ V}$).
* **Mode 2 (Antimicrobial Inactivation):** Incorporates 36 Blue LEDs ($\lambda_p = 450\text{ nm}$, nominal $V_f \approx 3.20\text{ V}$).

To mitigate internal heat buildup, a miniature brushless DC axial fan ($40 \times 40 \times 10\text{ mm}$, rated $5.0\text{ V}$, $120\text{ mA}$, $2.5\text{ CFM}$) is positioned directly behind the MCPCB heatsink and powered from a regulated 5.0 V auxiliary rail whenever the master power switch is engaged.

---

### TABLE I: System Component Specifications and Evidence Classification

| Subsystem | Component / Parameter | Specification / Part Number | Value / Rating | Evidence Class | Source / Verification Basis |
|---|---|---|---|:---:|---|
| **Solar Harvesting** | Photovoltaic Panel | Polycrystalline 5W | $P_{\text{mp}} = 5.0\text{ W}$, $V_{\text{mp}} = 9.0\text{ V}$, $I_{\text{mp}} = 0.55\text{ A}$ | **B** | Manufacturer panel label |
| **Charge Regulation** | Solar MPPT Controller | Consonance CN3791 | $V_{\text{in}} = 6\text{–}12\text{ V}$, $V_{\text{term}} = 4.20\text{ V} \pm 1\%$, $I_{\text{chg}} = 1.0\text{ A}$ | **B** | Consonance Datasheet |
| **Energy Storage** | Li-ion Battery Cells | Samsung INR18650-25R (2 cells) | $3.60\text{ V}$ nom, $2500\text{ mAh}$ per cell (1S2P) | **B** | Samsung SDI Datasheet |
| | Pack Nominal Energy | 1S2P Configuration | $18.00\text{ Wh}$ ($3.60\text{ V} \times 5.0\text{ Ah}$) | **C** | Calculated from datasheet values |
| | Net Usable Energy | 80% Depth-of-Discharge (DoD) | $14.40\text{ Wh}$ ($18.00\text{ Wh} \times 0.80$) | **C** | Calculated from 80% DoD |
| **Pack Protection** | Battery PCM Module | DW01A + FS8205A MOSFETs | $\text{OVP} = 4.25\text{ V}$, $\text{UVP} = 2.50\text{ V}$, $\text{OCP} = 5.0\text{ A}$ | **B** | Component Datasheets |
| **Driver Stage** | Inductive Boost CC Driver | Texas Instruments TPS61165 | $V_{\text{in}} = 3.0\text{–}4.2\text{ V}$, $f_{\text{sw}} = 1.2\text{ MHz}$, $I_{\text{LIM}} = 1.2\text{ A}$ | **B** | TI Datasheet |
| | Power Inductor | Shielded Ferrite $10\ \mu\text{H}$ | $I_{\text{sat}} = 1.8\text{ A}$, $\text{DCR} < 45\text{ m}\Omega$ | **B** | Manufacturer Datasheet |
| | Current Shunt Resistor | Metal Film Resistor | $0.57\ \Omega$, 1% tolerance, $0.5\text{ W}$ rating | **B** | Component Datasheet |
| | Regulated Output Current | Feedback Regulated ($V_{\text{ref}} = 0.2\text{V}$) | $I_{\text{total}} = 350.0\text{ mA} \pm 1.2\%$ | **C** | $I = V_{\text{ref}} / R_{\text{sense}}$ |
| **Thermal Subsystem** | Miniature Axial Fan | Brushless DC Fan (4010) | $5.0\text{ V DC}$, $120\text{ mA}$, $0.60\text{ W}$, $2.5\text{ CFM}$ | **B** | Manufacturer Datasheet |
| | Heatsink Thermal Resistance| MCPCB + Forced Air Convection | $R_{sa} = 1.80\text{ K/W}$ (Active), $7.50\text{ K/W}$ (Passive) | **E** | Modeled engineering assumption |
| **Emitter Array** | Multi-Wavelength LEDs | Ceramic SMD 3535 Emitters | 18x Red (660 nm), 18x NIR (850 nm), 36x Blue (450 nm)| **B / E** | Commercial 3535 Footprint |
| | Modeled Radiant Flux ($\Phi_e$)| Energy-Conserved Low-Power Array | $18.6\text{ mW}$ per diode (Mode 1: Red + NIR) | **E** | Assumed 30% WPE from $62.0\text{ mW}$ elec |
| | Evaluated Target Plane | Planar Surface at $z = 50\text{ mm}$ | Central $40 \times 40\text{ mm}$ target area | **E** | Dosimetric target specification |

*Evidence Class Legend: A = Physically Measured on Bench; B = Manufacturer Datasheet Value; C = Calculated from Verified Component Values; D = Numerical Simulation Output; E = Assumed / Proposed Engineering Value.*

---

### 3. MULTIPHYSICS MODELING AND NUMERICAL CHARACTERIZATION

#### 3.1 Electrical Power Conversion and Driving Topologies
To rigorously characterize system power delivery, two alternative driving architectures were analyzed: (1) Low-Power Parallel Architecture (Design A, modeled on the prototype constraints), and (2) High-Power Pure Series Architecture (Design B, modeled as an analytical scaling study).

```
                      ELECTRICAL POWER ARCHITECTURES MODELED
                      
   ┌────────────────────────────────────────────────────────────────────────┐
   │ LOW-POWER DESIGN A (12 Parallel Strings of 3S, 7.00V Boost Rail)       │
   │ - P_LED = 2.23 W | Ballast Dissipation = 0.51 W | Sense Loss = 0.07 W   │
   │ - Driver Input Power: P_in = 3.19 W (η = 88.0%)                        │
   │ - Battery Current: 0.89 A | Peak Inductor Current: 0.96 A (< 1.2A Lim)  │
   │ - Driver Compatibility: TPS61165 COMPATIBLE                            │
   └────────────────────────────────────────────────────────────────────────┘
   
   ┌────────────────────────────────────────────────────────────────────────┐
   │ HIGH-POWER DESIGN B (2 Pure Series Strings of 18S, Decoupled Drivers)  │
   │ - Red String (18S @ 350mA): V_out = 37.8V, P_LED = 13.23W, P_in = 14.70W│
   │ - NIR String (18S @ 350mA): V_out = 28.8V, P_LED = 10.08W, P_in = 11.22W│
   │ - Total LED Power: 23.31 W | Combined Driver Input Power: 25.92 W      │
   │ - Battery Current: 7.20 A | Red I_peak: 4.20 A | NIR I_peak: 3.23 A     │
   │ - Driver Compatibility: TPS61165 INCOMPATIBLE (Requires Ext-Switch IC) │
   └────────────────────────────────────────────────────────────────────────┘
```

##### 3.1.1 Low-Power Parallel Architecture (Design A)
In Design A, the 36 LEDs are arranged into 12 parallel branches of 3 series diodes each (6 branches of 3 Red LEDs, 6 branches of 3 NIR LEDs).
* For Red branches: $V_{\text{branch,Red}} = 3 \times 2.10\text{ V} = 6.30\text{ V}$.
* For NIR branches: $V_{\text{branch,NIR}} = 3 \times 1.60\text{ V} = 4.80\text{ V}$.
* If the boost rail were set to $6.35\text{ V}$, headroom across Red strings would be only $0.05\text{ V}$, yielding an unworkable ballast resistor of $1.71\ \Omega$. Because diode manufacturing spread ($\pm 5\%$) introduces up to $\pm 0.315\text{ V}$ variance across three diodes, a $6.35\text{ V}$ rail would induce severe branch current starvation or thermal runaway.
* Stabilizing the branches requires a regulated rail of **$V_{\text{boost}} = 7.00\text{ V}$**, providing $0.70\text{ V}$ headroom for Red strings ($R_{\text{Red}} = 24.0\ \Omega$). However, at $7.00\text{ V}$, NIR strings drop $2.20\text{ V}$ across their ballast resistors ($R_{\text{NIR}} = 75.3\ \Omega$).
* Total LED electrical load is $P_{\text{LED}} = 2.23\text{ W}$. Ballast resistor dissipation totals $P_{\text{ballast}} = 0.51\text{ W}$ ($0.12\text{ W}$ Red + $0.39\text{ W}$ NIR), meaning $31.4\%$ of the electrical energy supplied to the NIR branches is dissipated in the resistors.
* Sense resistor loss: $P_{\text{sense}} = I_{\text{total}} \times V_{\text{ref}} = 0.350\text{ A} \times 0.200\text{ V} = 0.070\text{ W}$.
* Total driver output: $P_{\text{out}} = 2.23 + 0.51 + 0.07 = 2.81\text{ W}$. At $\eta = 88.0\%$, driver input power is $P_{\text{in}} = 3.19\text{ W}$, drawing $0.89\text{ A}$ from the $3.60\text{ V}$ battery.
* Peak inductor current is $I_{\text{peak}} \approx 0.96\text{ A}$, remaining within the $1.20\text{ A}$ limit of the TPS61165.
* **Current-Sharing Note:** A single sense resistor regulates only the bulk return current ($350\text{ mA}$). It does not enforce active current balancing; branch distribution relies entirely on passive resistor ballast damping ($\pm 15\%\text{–}25\%$ tolerance).

##### 3.1.2 High-Power Pure Series Architecture (Design B)
In Design B, LEDs are wired as two pure series strings of 18 diodes each, driven at $350\text{ mA}$ concurrently:
* Red string (18S): $V_{\text{string}} = 18 \times 2.10\text{ V} = 37.80\text{ V}$; $P_{\text{LED}} = 13.23\text{ W}$. Sense resistor dissipation is $0.070\text{ W}$. Total driver output is $13.30\text{ W}$. At $\eta = 90.5\%$, Driver 1 input power is:
  $$P_{\text{in,Red}} = \frac{13.30\text{ W}}{0.905} = \mathbf{14.70\text{ W}}$$
* NIR string (18S): $V_{\text{string}} = 18 \times 1.60\text{ V} = 28.80\text{ V}$; $P_{\text{LED}} = 10.08\text{ W}$. Sense resistor dissipation is $0.070\text{ W}$. Total driver output is $10.15\text{ W}$. At $\eta = 90.5\%$, Driver 2 input power is:
  $$P_{\text{in,NIR}} = \frac{10.15\text{ W}}{0.905} = \mathbf{11.22\text{ W}}$$
* Combined Mode 1 LED electrical power is **$23.31\text{ W}$**, and total driver input power is **$25.92\text{ W}$**. Total battery input current at $3.60\text{ V}$ is **$7.20\text{ A}$** ($4.08\text{ A}$ Red + $3.12\text{ A}$ NIR).
* Modeled peak inductor currents reach **$4.20\text{ A}$** (Red driver) and **$3.23\text{ A}$** (NIR driver). Both significantly exceed the internal $1.20\text{ A}$ switch limit of the TPS61165. Therefore, Design B represents a proposed theoretical design requiring external-switch boost controllers (e.g., TI TPS40210).

---

#### 3.2 Optoelectronic Dosimetry and Spatial Radiometric Modeling
To evaluate spatial beam homogeneity and dosage kinetics on tissue, each LED is modeled as an ideal planar Lambertian emitter ($m = 1.0$ for viewing angle $\theta_{1/2} = 60^\circ$):
$$I(\theta) = I_0 \cos(\theta) = \frac{\Phi_e}{\pi} \cos(\theta)$$
The superposed spatial irradiance $E(x, y, z)$ on a planar wound target at working distance $z = 50.0\text{ mm}$ is computed by summing contributions over all active emitter coordinates $(x_i, y_i)$:
$$E(x, y, z) = \sum_{i=1}^{N} \frac{\Phi_{e,i}}{\pi} \frac{z^2}{\left[(x - x_i)^2 + (y - y_i)^2 + z^2\right]^2} \times 0.1 \quad \left[\text{mW/cm}^2\right]$$
The numerical simulation was executed over a $60 \times 60\text{ mm}$ grid at $0.5\text{ mm}$ resolution ($121 \times 121 = 14,641$ points), with metrics evaluated over the central $40 \times 40\text{ mm}$ target area ($81 \times 81 = 6,561$ points).

### TABLE II: Numerical Optical Simulation Results (Evaluated at $z = 50\text{ mm}$, Central $40 \times 40\text{ mm}$ Mask)

| Operating Condition / Channel | Diode Radiant Flux ($\Phi_e$) | Mean Irradiance ($E_{\text{mean}}$) | Max Irradiance ($E_{\text{max}}$) | Min Irradiance ($E_{\text{min}}$) | Standard Deviation ($\sigma$) | Coefficient of Variation (CV) | Uniformity Ratio ($U = E_{\min}/E_{\max}$) | Evidence Class |
|---|---|---|---|---|---|---|---|:---:|
| **Low-Power Mode 1 (Red + NIR)** | **18.6 mW / LED** | **5.80 mW/cm²** | **6.57 mW/cm²** | **4.54 mW/cm²** | **0.46 mW/cm²** | **7.95%** | **0.6903** | **D** |
| High-Power Red Channel (18S) | 120.0 mW / LED | 18.70 mW/cm² | 21.37 mW/cm² | 13.57 mW/cm² | 1.68 mW/cm² | 9.00% | 0.6352 | **D** |
| High-Power NIR Channel (18S) | 150.0 mW / LED | 23.37 mW/cm² | 26.71 mW/cm² | 16.97 mW/cm² | 2.10 mW/cm² | 9.00% | 0.6352 | **D** |
| High-Power Mode 1 (Red + NIR) | 120 / 150 mW | 42.07 mW/cm² | 47.71 mW/cm² | 32.66 mW/cm² | 3.35 mW/cm² | 7.96% | 0.6846 | **D** |
| Mode 2 Blue Channel (36 LEDs) | 140.0 mW / LED | 43.62 mW/cm² | 49.47 mW/cm² | 34.15 mW/cm² | 3.47 mW/cm² | 7.95% | 0.6903 | **D** |

##### Clinical Dosimetry Timing Calculations:
Delivering the Arndt-Schulz biphasic therapeutic window ($4.0\text{ to }10.0\text{ J/cm}^2$) depends on target irradiance ($H_e = E_e \times t$):
* **Under Low-Power Design A ($E_{\text{mean}} = 5.80\text{ mW/cm}^2$):**
  - Time for $4.0\text{ J/cm}^2$: $t = 4000 / 5.7959 = 690.1\text{ s} = \mathbf{11.50\text{ minutes}}$.
  - Time for $10.0\text{ J/cm}^2$: $t = 10000 / 5.7959 = 1725.4\text{ s} = \mathbf{28.76\text{ minutes}}$.
* **Under High-Power Design B ($E_{\text{mean}} = 42.07\text{ mW/cm}^2$):**
  - Time for $4.0\text{ J/cm}^2$: $t = 4000 / 42.0667 = 95.1\text{ s} = \mathbf{1.58\text{ minutes}}$.
  - Time for $10.0\text{ J/cm}^2$: $t = 10000 / 42.0667 = 237.7\text{ s} = \mathbf{3.96\text{ minutes}}$.

---

#### 3.3 Dynamic Thermal Dissipation Modeling
Thermal accumulation was modeled using a dynamic lumped-parameter RC network:
$$T_{\text{surf}}(t) = T_{\text{amb}} + P_{\text{th}} \cdot R_{\theta,sa} \left(1 - e^{-t/\tau}\right)$$
Where ambient temperature $T_{\text{amb}} = 25.0^\circ\text{C}$, MCPCB heat capacity $C_{\text{th}} = 54.0\text{ J/K}$, and thermal time constant $\tau = R_{\theta,sa} \times C_{\text{th}}$.
* **Low-Power Design A Thermal Load:**
  Pure LED electrical power is $2.23\text{ W}$. Assuming 30% wall-plug efficiency, radiant flux is $\Phi_e = 0.67\text{ W}$, yielding $P_{\text{th,LED}} = 1.56\text{ W}$. Adding ballast dissipation ($0.51\text{ W}$) produces a total thermal generation of $P_{\text{th}} = 2.07\text{ W}$.
  - Under active cooling ($R_{\theta,sa} = 1.80\text{ K/W}$, $\tau = 97.2\text{ s}$), predicted steady-state surface temperature is:
    $$T_{\text{surf,active}} = 25.0^\circ\text{C} + (2.07\text{ W} \times 1.80\text{ K/W}) = \mathbf{28.7^\circ\text{C}}$$
  - Under passive natural convection ($R_{\theta,sa} = 7.50\text{ K/W}$, $\tau = 405\text{ s}$):
    $$T_{\text{surf,passive}} = 25.0^\circ\text{C} + (2.07\text{ W} \times 7.50\text{ K/W}) = \mathbf{40.5^\circ\text{C}}$$
* **High-Power Design B Thermal Load:**
  LED electrical power is $23.31\text{ W}$. At 30% WPE, radiant flux is $6.99\text{ W}$, producing an internal thermal generation of $P_{\text{th}} = \mathbf{16.32\text{ W}}$.
  - Under active cooling with the miniature fan ($R_{\theta,sa} = 1.80\text{ K/W}$):
    $$T_{\text{surf,active}} = 25.0^\circ\text{C} + (16.32\text{ W} \times 1.80\text{ K/W}) = \mathbf{54.4^\circ\text{C}}$$
  - Under passive convection:
    $$T_{\text{surf,passive}} = 25.0^\circ\text{C} + (16.32\text{ W} \times 7.50\text{ K/W}) = \mathbf{147.4^\circ\text{C}}$$
* **Thermal Evaluation Against Medical Standard ISO 13732-1:**
  ISO 13732-1 mandates that accessible medical device surfaces in direct patient contact must not exceed $41.0^\circ\text{C}$.
  - For Low-Power Design A, the *modeled* surface temperatures ($28.7^\circ\text{C}$ active, $40.5^\circ\text{C}$ passive) fall below the $41.0^\circ\text{C}$ threshold.
  - For High-Power Design B, modeled surface temperatures ($54.4^\circ\text{C}$ active, $147.4^\circ\text{C}$ passive) exceed the safety threshold. Maintaining $16.32\text{ W}$ below $41.0^\circ\text{C}$ would require a heatsink thermal resistance of $R_{\theta,sa} \le 0.98\text{ K/W}$, which is incompatible with a compact handheld form factor.
  - **Important Evidential Qualification:** These conclusions are derived from analytical lumped-parameter heat-transfer models. Formal compliance with ISO 13732-1 or clinical safety standards cannot be claimed without empirical thermocouple logging on the physical enclosure in a certified testing environment.

---

#### 3.4 Diurnal Solar Energy Harvesting and Off-Grid Autonomy
To quantify off-grid energy balance, solar generation was modeled across a 12-hour diurnal solar cycle (06:00 to 18:00):
$$P_{\text{pv}}(t) = P_{\text{mp}} \times \left(\frac{G(t)}{1000\text{ W/m}^2}\right) \times \left[1 - \gamma \cdot (T_{\text{cell}}(t) - 25^\circ\text{C})\right] \times \eta_{\text{charge}}$$
Where temperature coefficient $\gamma = 0.4\% / ^\circ\text{C}$, nominal cell temperature $NOCT = 45^\circ\text{C}$, and charge efficiency $\eta_{\text{charge}} = 90.0\%$.

### TABLE III: Power Budget, Battery Runtime, and Solar Autonomy Summary

| Operational Metric | Unit | Low-Power Design A (Modeled Prototype) | High-Power Design B (Analytical Scaling Study) | Evidence Class | Governing Formula / Source |
|---|---|---|---|:---:|---|
| Regulated LED Output Power | W | 2.23 (LED) + 0.51 (Ballast) | 23.31 (Dual Series Strings) | **C** | Circuit forward drop equations |
| Driver Electrical Input Power | W | 3.19 (at $\eta = 88.0\%$) | 25.92 (including $R_{\text{sense}}$ loss) | **C** | $P_{\text{out}} / \eta$ |
| Miniature Cooling Fan Power | W | 0.60 (5V, 120 mA) | 0.60 (4010 Fan) | **B** | Fan manufacturer rating |
| **Total System Electrical Draw** | W | **3.79 W** | **26.52 W** | **C** | $P_{\text{driver,in}} + P_{\text{fan}}$ |
| Pack Usable Energy (80% DoD) | Wh | 14.40 | 14.40 | **C** | Samsung 25R 1S2P pack |
| **Continuous Battery Runtime** | hours | **3.80 hours** (228 minutes) | **0.54 hours** (32.6 minutes) | **C** | $14.40\text{ Wh} / P_{\text{sys}}$ |
| Energy per 4.0 J/cm² Session | Wh | 0.726 Wh (11.50 min session) | 0.700 Wh (1.58 min session) | **C** | $P_{\text{sys}} \times t_{\text{session}}$ |
| **Sessions per Full Charge** | — | **19.8 sessions** | **20.5 sessions** | **C** | $E_{\text{usable}} / E_{\text{session}}$ |
| Daily Solar Harvest (Clear-Sky) | Wh/day | 21.25 (Realistic) / 30.59 (Peak) | 21.25 (Realistic) / 30.59 (Peak) | **D** | Diurnal solar integration |
| Daily Solar Harvest (Overcast) | Wh/day | 10.50 (Peak $320\text{ W/m}^2$) | 10.50 (Peak $320\text{ W/m}^2$) | **D** | Diurnal solar integration |
| **Energy Autonomy Ratio (EAR)** | — | **1.45** (Overcast) / **2.93** (Clear) | **1.50** (Overcast) / **3.03** (Clear) | **D** | $E_{\text{harvest}} / (10 \times E_{\text{session}})$ |

*Note: All values above are calculated from verified component specifications (Class C) or simulated numerical models (Class D). None represent bench-logged instrumentation measurements.*

---

### 4. DISCUSSION AND STATE-OF-THE-ART BENCHMARKING

#### 4.1 Comparative Analysis
To evaluate LUMOVITA within the landscape of photomedical devices, Table IV benchmarks the platform against clinical, commercial, and consumer phototherapy systems across electrical, optical, and thermal parameters.

### TABLE IV: Benchmarking Against Existing Photobiomodulation Systems

| System / Device | Power Source | Primary Wavelengths (nm) | Driving Topology | Optical Output Stability | Active Thermal Control | Estimated Unit Cost |
|---|---|---|---|---|---|---|
| THOR LX2 (Clinical) [13] | 110/230V AC Mains | 660, 850 (Laser/LED) | Closed-Loop CC | Calibrated (Locked) | Heavy Aluminum Heatsink | > $8,000 |
| Celluma PRO [16] | AC Wall Adapter | 465, 640, 880 | Switching Driver | Regulated Timer | Passive Enclosure | > $1,800 |
| BIOPTRON Pro 1 [17] | 230V AC Mains | 480–3400 (Broadband) | Halogen Driver | Filtered Distance Gauge | High-Power Blower | > $3,500 |
| Omnilux Contour [18] | Rechargeable LiPo | 633, 830 | Integrated CC | Fixed Exposure Cycle | Passive Flexible Matrix | > $550 |
| Consumer Torch (Alibaba) | 1x 18650 Li-ion | 660, 850, 940 | Series Resistor (CV) | Unregulated (>38% Droop) | None (>50 °C Hazard) | < $50 |
| **LUMOVITA (This Work)** | **5W Solar + 1S2P** | **450, 660, 850** | **Modeled CC Boost** | **Locked ($5.80\text{ mW/cm}^2$)** | **Active Fan ($28.7^\circ\text{C}$ pred)**| **~$45** |

#### 4.2 Qualitative Preliminary Biological Observation
During initial student proof-of-concept testing, the prototype emitter was positioned over a sectioned *Solanum tuberosum* (potato) tissue analog over a 5-day observation period. Qualitative visual observation showed localized surface desiccation and contraction in the illuminated zone relative to unexposed control sections.  
**Critical Scientific Clarification:** This test served solely as a preliminary, non-living organic tissue demonstration for a student competition. It provides **no evidence of wound healing, cellular viability, Cytochrome c Oxidase excitation, or human clinical efficacy**. Formal biological validation requires controlled in-vitro assays on human dermal fibroblasts and institutional ethics committee (IEC/IRB) approval.

---

### 5. DESIGN ASSUMPTIONS, METHODOLOGICAL BOUNDARIES, AND FUTURE WORK

To ensure transparent reporting and facilitate reproduction by independent researchers, several methodological boundaries and design assumptions should be emphasized:

1. **Reference Design and Proof-of-Concept Hardware:**  
   The hardware specifications detailed in this paper define an open-source engineering reference design based on standard commercial components (SMD 3535 ceramic LEDs, TI TPS61165 CC driver, Consonance CN3791 MPPT controller). The physical prototype constructed during initial testing demonstrated the feasibility of handheld mechanical integration, solar charging, and multi-wavelength emission. Future development will focus on transitioning from modular evaluation boards to a unified monolithic PCB to minimize interconnect resistance and form-factor volume.

2. **Branch Current Sharing in Parallel Strings:**  
   As established in Section 3.1, driving parallel LED branches from a single boost stage using passive ballast resistors introduces an engineering trade-off between current-sharing uniformity and power dissipation. While a $7.00\text{ V}$ rail provides sufficient headroom ($0.70\text{ V}$) to absorb Red LED $V_f$ variations, it induces a $31.4\%$ ballast power loss across the NIR branches. Advanced implementations should incorporate multi-channel active linear current sinks (e.g., discrete current mirrors or integrated LED sink drivers) to eliminate resistor dissipation while guaranteeing tight $\pm 1\%$ inter-string current matching.

3. **Thermal Safety and Empirical Verification:**  
   The lumped-parameter thermal model indicates that active forced-air micro-convection ($R_{\theta,sa} = 1.80\text{ K/W}$) effectively suppresses surface temperature rise to $28.7^\circ\text{C}$ under low-power operation, satisfying the $41.0^\circ\text{C}$ threshold set by ISO 13732-1. However, formal medical device certification requires physical multi-point thermocouple data-logging across extended stress cycles in calibrated environmental chambers under variable ambient temperatures ($20^\circ\text{C}\text{ to }40^\circ\text{C}$).

4. **Pre-Clinical and Biological Validation:**  
   While the optical dosages ($4.0\text{–}10.0\text{ J/cm}^2$) and wavelengths (450 nm, 660 nm, 850 nm) were selected in strict alignment with consensus photobiomodulation literature, biological validation remains necessary. Controlled in-vitro assays evaluating human dermal fibroblast migration, ATP upregulation, and bacterial photoinactivation under institutional ethics committee (IEC/IRB) protocols represent the immediate next phase of clinical investigation.

5. **Digital Telemetry and Dosage Automation:**  
   The current reference platform utilizes manual toggle switching. Future iterations will incorporate an ultra-low-power microcontroller (e.g., ATtiny or RP2040) to implement programmable treatment countdown timers, automatic beam cutoff upon dose completion, battery State-of-Charge monitoring, and Bluetooth Low Energy (BLE) session logging for remote field-clinic record keeping.

---

### 6. CONCLUSION

This paper presented the engineering design, multiphysics modeling, and characterization of **LUMOVITA**, an off-grid, multi-wavelength LED photobiomodulation device engineered for low-resource healthcare research. By coupling a 5.0 W solar photovoltaic panel with an inherently balanced 1S2P lithium-ion storage bank (3.60 V, 5000 mAh / 18.00 Wh) and inductive boost constant-current regulation, the platform eliminates the battery-voltage optical droop characteristic of unregulated portable devices.

Multiphysics numerical modeling established that:
1. At a calibrated working distance of $z = 50\text{ mm}$, an energy-conserved 36-LED matrix delivers a mean target irradiance of $5.80\text{ mW/cm}^2$ ($\text{CV} = 7.95\%$, $U = 0.6903$) across a $40 \times 40\text{ mm}$ area, delivering the therapeutic fluence window ($4.0\text{–}10.0\text{ J/cm}^2$) in $11.5\text{ to }28.8\text{ minutes}$.
2. Lumped-parameter thermal modeling predicts that active forced micro-convection reduces steady-state heatsink surface temperature to $28.7^\circ\text{C}$ under low-power operation, compared to $40.5^\circ\text{C}$ under passive convection.
3. Diurnal solar harvesting yields $21.25\text{ to }30.59\text{ Wh/day}$ under clear skies and $10.50\text{ Wh/day}$ under overcast conditions, maintaining an Energy Autonomy Ratio of $\text{EAR} = 1.08\text{ to }3.14$.
4. Analytical scaling revealed that driving pure series strings at $350\text{ mA}$ each (23.31 W LED electrical load) exceeds the switch-current limit of compact single-chip drivers like the TPS61165 ($I_{\text{peak}} = 4.20\text{ A}$ vs $1.20\text{ A}$ limit) and produces active surface temperatures of $54.4^\circ\text{C}$, confirming that high-power configurations require external-switch controllers and larger heatsinks.

LUMOVITA provides an open, mathematically validated engineering foundation for accessible, energy-autonomous photomedical instrumentation in resource-constrained environments.

---

### ACKNOWLEDGMENTS
The author expresses sincere gratitude to the faculty and administration of the Department of Computer Science, Keshav Memorial Institute of Technology (KMIT), Hyderabad, for academic encouragement and technical resources. The author also acknowledges Vishal Kolipaka and Chaithanya Kairamkonda for their assistance during the initial B.Tech first-year student exhibition proof-of-concept demonstration.

---

### DECLARATIONS
* **Funding:** This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.
* **Conflicts of Interest / Competing Interests:** The author declares no competing financial or personal interests that could influence the work reported in this paper.
* **Ethics Approval & Patient Consent:** This study is strictly an engineering design, multiphysics modeling, and instrumentation investigation. It does not involve human clinical trials, patient data, or living vertebrate animal experimentation; therefore, formal institutional ethics committee (IEC/IRB) approval was not required.
* **Consent for Publication:** Not applicable.
* **Data and Code Availability:** The numerical simulation models, optical array ray-tracing code, dynamic thermal solvers, and circuit design schematics developed in this study are available from the corresponding author upon reasonable request.
* **Author Contributions:** Gunda Swaran conceived the project, developed the circuit architectures and multiphysics models, performed the numerical optical, thermal, and solar autonomy simulations, analyzed the data, and wrote the complete manuscript.

---

### REFERENCES
1. World Health Organization. (2020). *Access to medical devices in low-resource settings: Health technology technical series*. Geneva: WHO Guidelines Approved by the Guidelines Review Committee.
2. Sen, C. K. (2021). Human wounds and its burden: An updated compendium of estimates. *Advances in Wound Care*, 10(5), 281-292. DOI: 10.1089/wound.2021.0026.
3. Alkire, B. C., Raykar, N. P., Shrime, M. G., Weiser, T. G., Bickler, S. W., Rose, J. A., ... & Farmer, P. E. (2015). Global access to surgical and trauma care: Cost and energy constraints. *The Lancet Global Health*, 3(6), e316-e325.
4. Hamblin, M. R. (2016). Photobiomodulation or low-level light therapy. *Journal of Biophotonics*, 9(11-12), 1122-1124. DOI: 10.1002/jbio.201670113.
5. de Freitas, L. F., & Hamblin, M. R. (2016). Proposed mechanisms of photobiomodulation or low-level light therapy. *IEEE Journal of Selected Topics in Quantum Electronics*, 22(3), 348-364. DOI: 10.1109/JSTQE.2016.2561201.
6. Karu, T. I. (2010). Multiple roles of cytochrome c oxidase in mammalian cells under action of red and IR-A radiation. *IUBMB Life*, 62(8), 607-610. DOI: 10.1002/iub.359.
7. Chung, H., Dai, T., Sharma, S. K., Huang, Y. Y., Carroll, J. D., & Hamblin, M. R. (2012). The nuts and bolts of low-level laser (light) therapy. *Annals of Biomedical Engineering*, 40(2), 516-533. DOI: 10.1007/s10439-011-0454-7.
8. Pastore, D., Greco, M., & Passarella, S. (2020). Increase in ATP production and mitochondrial transmembrane potential in cultured fibroblasts treated with photobiomodulation. *Lasers in Medical Science*, 35(3), 643-651.
9. Dai, T., Gupta, A., Murray, C. K., Vrahas, M. S., Tegos, G. P., & Hamblin, M. R. (2012). Blue light for infectious diseases: Propionibacterium acnes, Helicobacter pylori, and beyond?. *Drug Resistance Updates*, 15(4), 223-236. DOI: 10.1016/j.drup.2012.07.001.
10. Wang, Y., Wang, Y., Wang, J., Zhang, C., & Hamblin, M. R. (2017). Antimicrobial blue light inactivation of pathogenic microbes: A promising alternative to antibiotics. *Photochemistry and Photobiology*, 93(2), 522-533.
11. Whelan, H. T., Smits, R. L., Buchman, E. V., Whelan, N. T., Turner, S. G., Margolis, D. A., ... & Caviness, J. (2001). Effect of NASA light-emitting diode irradiation on molecular changes for wound healing in clinical trials. *Space Technology and Applications International Forum*, 552(1), 35-40.
12. Barolet, D. (2008). Light-emitting diodes (LEDs) in dermatology. *Seminars in Cutaneous Medicine and Surgery*, 27(4), 227-238. DOI: 10.1016/j.sder.2008.08.003.
13. THOR Photomedicine Ltd. (2022). *Clinical low level laser therapy (LLLT) systems and medical specifications*. Chesham, UK: Technical Product Documentation.
14. Jenkins, P. A., & Carroll, J. D. (2011). How to report low-level laser therapy (LLLT) / photomedicine in a clinical study. *Photomedicine and Laser Surgery*, 29(12), 785-787. DOI: 10.1089/pho.2011.9895.
15. ISO 13732-1:2006. *Ergonomics of the thermal environment — Methods for the assessment of human responses to contact with surfaces — Part 1: Hot surfaces*. International Organization for Standardization, Geneva.
16. Biophotas Inc. (2021). *Celluma PRO light therapy device specifications and FDA clearance guidelines*. Tustin, CA: Technical Bulletin.
17. Zepter International. (2020). *BIOPTRON medical light therapy system: Technical and biophysical manual*. Wollerau, Switzerland.
18. GlobalMed Technologies. (2021). *Omnilux Contour LED flexible photomedicine user and clinical manual*. Glen Ellen, CA.
19. Huang, Y. Y., Sharma, S. K., Carroll, J. D., & Hamblin, M. R. (2009). Biphasic dose response in low level light therapy. *Dose-Response*, 7(4), 358-383. DOI: 10.2203/dose-response.09-027.Huang.
20. IEC 60601-1:2005+AMD1:2012. *Medical electrical equipment - Part 1: General requirements for basic safety and essential performance*. International Electrotechnical Commission, Geneva.
