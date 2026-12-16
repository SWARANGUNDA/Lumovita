"""LUMOVITA V3.0 — 8-Page Interactive Virtual Prototype & Multiphysics Research Laboratory.

All metrics originate directly from executable physics models or verified exported CSV datasets.
Zero hardcoded outputs, zero fabricated telemetry, zero clinical diagnosis claims.
Launch: streamlit run app.py
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

V3_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(V3_ROOT))

from dashboard.data_bridge import get_params, load_csv_cached, load_nasa_hourly, get_models
from models.integrated_optical_thermal import ThermalPlantPerturbations

st.set_page_config(
    page_title="LUMOVITA V3.0 Virtual Research Lab",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark Navy & Cyan Scientific Theme CSS
st.markdown("""
<style>
  .stApp { background-color: #0b1120; color: #e2e8f0; }
  [data-testid="stSidebar"] { background-color: #111827; border-right: 1px solid #1e293b; }
  h1, h2, h3 { color: #38bdf8; font-weight: 700; }
  .sim-disclaimer {
    background: rgba(245, 158, 11, 0.14); border: 1px solid #f59e0b; color: #fde68a;
    padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; margin-bottom: 12px;
  }
  .badge-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
  .wl-red { background:#7f1d1d; color:#fecaca; padding:2px 8px; border-radius:99px; font-size:0.78rem; }
  .wl-nir { background:#4c1d95; color:#ddd6fe; padding:2px 8px; border-radius:99px; font-size:0.78rem; }
  .wl-blue { background:#1e3a8a; color:#bfdbfe; padding:2px 8px; border-radius:99px; font-size:0.78rem; }
</style>
""", unsafe_allow_html=True)

models = get_models()
params = models["params"]
batt = models["battery"]
elec = models["elec"]
opt = models["opt"]
therm = models["therm"]
em = models["em"]
ith = models["ith"]

PAGES = [
    "1. Project Overview",
    "2. Virtual Device",
    "3. Optical Simulation",
    "4. Thermal Simulation",
    "5. Solar & Battery Simulation",
    "6. Integrated Simulation",
    "7. Optimization & Research Results",
    "8. Research Documentation",
]

with st.sidebar:
    st.title("LUMOVITA V3.0")
    st.caption("Computational Multiphysics Platform")
    st.markdown(
        '<div class="badge-row"><span class="wl-red">660 nm Red</span>'
        '<span class="wl-nir">850 nm NIR</span><span class="wl-blue">451 nm Blue</span></div>',
        unsafe_allow_html=True,
    )
    q_page = st.query_params.get("page", "0")
    try:
        q_idx = max(0, min(len(PAGES) - 1, int(q_page)))
    except ValueError:
        q_idx = 0
    page = st.radio("Research Laboratory Navigation", PAGES, index=q_idx)
    st.markdown("---")
    st.caption("Lead Researcher: Gunda Swaran (KMIT Hyderabad)")
    st.caption("Status: Purely Computational Study (Seed 20261215)")

st.markdown(
    '<div class="sim-disclaimer"><strong>SIMULATED COMPUTATIONAL MODEL OUTPUTS ONLY:</strong> '
    'LUMOVITA V3.0 is an unbuilt engineering framework. It provides zero medical diagnosis, '
    'clinical efficacy validation, or IEC/ISO certified hardware compliance.</div>',
    unsafe_allow_html=True,
)

# =============================================================================
# PAGE 1 — PROJECT OVERVIEW
# =============================================================================
if page == PAGES[0]:
    st.header("LUMOVITA V3.0 — Project Overview & Architecture")
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.markdown("""
        **Primary Objective:** Establish an audited, parameter-traceable computational research framework coordinating
        finite-array multi-wavelength LED optics, TPS61165 switch-current limits, receding-horizon predictive thermal cooling,
        and NASA POWER `2024` off-grid solar scheduling.

        **Confirmed Lineage:**
        * **V1.0 (2025):** Physically assembled preliminary LED illumination demonstrator (expo qualitative test only).
        * **V2.0 (2026):** Conceptual unbuilt redesign audited in `LUMOVITA_SCIENTIFIC_AUDIT_REPORT.md`.
        * **V3.0 (Present):** Verified computational framework (`122` sourced parameters, `8,784 h` solar dataset, automated `pytest` checks).
        """)
    with c2:
        df_fin = load_csv_cached("reports/LUMOVITA_FINAL_COMPARISON.csv")
        st.subheader("5-Configuration Stressed Summary (35°C + Step+30mm)")
        st.dataframe(df_fin[["config_id", "worst_ch_cv_pct", "max_t_hs_c", "fluence_error_pct", "session_energy_wh"]], use_container_width=True)

    st.subheader("Centralized Single-Source Parameter Registry (`config/parameter_sources.csv`)")
    df_psrc = load_csv_cached("config/parameter_sources.csv")
    st.dataframe(df_psrc, height=240, use_container_width=True)

# =============================================================================
# PAGE 2 — VIRTUAL DEVICE
# =============================================================================
elif page == PAGES[1]:
    st.header("Virtual Device & V3.0 Design A Point-to-Point Wiring Blueprint")
    st.info(
        "Computational Design A Specification (Unbuilt in V3.0): Corrected single TPS61165 switched dual-bank topology, "
        "TPS61023 5.0 V auxiliary fan boost, external CN3791 power-path guard, and NTC thermistor / Pin-3 CTRL lines."
    )

    c1, c2, c3 = st.columns(3)
    v_mode = c1.selectbox("SW2 Mode Bank Selector", ["mode1", "mode2_blue"])
    v_z = c2.slider("Working Distance z (mm)", 20, 150, 50)
    v_soc = c3.slider("1S2P Pack SoC (%)", 10, 100, 85) / 100.0

    v_oc = batt.v_oc_from_soc(v_soc)
    i_lim_cap = elec.max_tps61165_current_a(max(2.8, v_oc), 6.6 if v_mode == "mode1" else 6.2)
    i_cmd_eff = min(elec.i_out_bulk, i_lim_cap)
    op = elec.evaluate_mode_at_operating_point(v_mode, i_cmd_eff, max(2.8, v_oc), t_j_c=35.0)
    ctrl_pct = (i_cmd_eff / elec.i_out_bulk) * 100.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Pack OCV (V)", f"{v_oc:.2f} V", f"SoC {v_soc*100:.0f}%")
    m2.metric("Active Rail / Current", f"{op['v_rail_v']:.2f} V", f"{i_cmd_eff*1000:.1f} mA")
    m3.metric("TPS61165 Peak Switch", f"{op['i_peak_a']:.2f} A", f"Limit <= {elec.i_lim_min:.2f} A")
    m4.metric("CTRL Pin-3 Command", f"{ctrl_pct:.1f}%", "Pin-3 PWM / EasyScale")

    tab_proto, tab_interactive, tab_wire, tab_svg = st.tabs([
        "Compact Prototype Concept (3D Visual)",
        "Interactive Hardware & PCB Workbench (Live Switches)",
        "300-DPI Point-to-Point Wiring Blueprint & Schedule",
        "Live Parametric Block Schematic (SVG)",
    ])
    with tab_proto:
        proto_path = V3_ROOT / "results" / "figures" / "fig38_v3_compact_prototype_concept.png"
        if proto_path.exists():
            st.image(
                str(proto_path),
                caption=(
                    "Conceptual flush-nesting foldable packaging visualization of LUMOVITA V3.0 Design A showing the slim 5.0 Wp solar base pod, "
                    "CNC-milled storage pocket, front SW1 (POWER) and SW2 (M1 / OFF / M2) micro-switches, CHG / 41C status LEDs, "
                    "center-rear knurled titanium folding arm, ventilated aluminum MCPCB emitter head with NTC thermistor, and illuminated 40x40 mm optical target pad "
                    "(conceptual visualization only; not physically fabricated in V3.0)."
                ),
            )
            st.caption(
                "Note: Inside this compact chassis, the single TPS61165 CC boost, TPS61023 5.0 V aux boost, CN3791 + Power-Path OR-ing, "
                "MCU controller, and 1S2P INR18650-25R pack are arranged per the audited Design A wiring workbench."
            )
        else:
            st.warning("Conceptual prototype render not found.")

    with tab_interactive:
        wb_path = V3_ROOT / "virtual_lab" / "lumovita_v3_hardware_workbench.html"
        if wb_path.exists():
            components.html(wb_path.read_text(encoding="utf-8"), height=960, scrolling=True)
        else:
            st.warning("Interactive HTML workbench not found.")

    with tab_wire:
        diag_path = V3_ROOT / "results" / "figures" / "fig37_v3_virtual_wiring_diagram.png"
        if diag_path.exists():
            st.image(str(diag_path), caption="LUMOVITA V3.0 Audited Design A Virtual Circuit & Point-to-Point Wiring Diagram (300 DPI).")

        loop_filter = st.selectbox(
            "Inspect Wiring Subsystem Loop",
            [
                "All Wires (W1–W17 / 18 Leads)",
                "1. Solar Harvest & Power-Path (W1–W4)",
                "2. Battery Bus, 5V Aux Boost & MCU Loop (W5–W14)",
                "3. TPS61165 Driver, SW2 & Dual 36-LED Banks (W15–W17)",
            ],
        )
        wire_rows = [
            {"Wire": "W1", "Loop": "1. Solar", "From": "5W PV [PV+]", "To": "CN3791 [VIN+]", "Rating": "9.0 Vmp MPPT Input (0.556 A)"},
            {"Wire": "W2", "Loop": "1. Solar", "From": "5W PV [PV-]", "To": "CN3791 [VIN-]", "Rating": "PV Negative Ground Return"},
            {"Wire": "W3", "Loop": "1. Solar", "From": "CN3791 [BAT+] + Ext OR-ing", "To": "1S2P PCM [P+ Bus]", "Rating": "4.20 V CC/CV + OR-ing Guard (90% eta)"},
            {"Wire": "W4", "Loop": "1. Solar", "From": "CN3791 [BAT-]", "To": "1S2P PCM [P- GND]", "Rating": "Charger Ground Return"},
            {"Wire": "W5", "Loop": "2. Power/Cool", "From": "1S2P PCM [P+]", "To": "SW1 Master [IN]", "Rating": "3.0–4.2 V (5.357 A OCP)"},
            {"Wire": "W6", "Loop": "2. Power/Cool", "From": "SW1 Master [OUT]", "To": "TPS61023 + MCU [V_SW]", "Rating": "Switched System Bus V_SW"},
            {"Wire": "W7", "Loop": "2. Power/Cool", "From": "1S2P PCM [P-]", "To": "Common System GND", "Rating": "Master System Ground Return"},
            {"Wire": "W8", "Loop": "2. Power/Cool", "From": "TPS61023 [5.0V OUT]", "To": "4010 Fan [FAN 5V+]", "Rating": "5.0 V Aux Rail (0.652 W max, 92% eta)"},
            {"Wire": "W9", "Loop": "2. Power/Cool", "From": "4010 Fan [FAN -]", "To": "Common System GND", "Rating": "Fan Aux Return Path"},
            {"Wire": "W10", "Loop": "2. Power/Cool", "From": "SW1 Master [OUT]", "To": "TPS61165 [VIN+]", "Rating": "Main Boost Input (I_pk <= 0.96 A)"},
            {"Wire": "W11", "Loop": "2. Power/Cool", "From": "Common System GND", "To": "TPS61165 [GND-]", "Rating": "Driver Power Ground"},
            {"Wire": "W12", "Loop": "2. Power/Cool", "From": "MCU [CTRL Out]", "To": "TPS61165 [Pin 3 CTRL]", "Rating": "EasyScale / 5–40 kHz PWM (20–100%)"},
            {"Wire": "W13", "Loop": "2. Power/Cool", "From": "MCU [FAN_PWM]", "To": "TPS61023 [EN/PWM]", "Rating": "Predictive MPC Duty u_fan"},
            {"Wire": "W14", "Loop": "2. Power/Cool", "From": "MCPCB [NTC Sensor]", "To": "MCU [ADC_TEMP]", "Rating": "Heatsink Guard (T_hs <= 41.0 C)"},
            {"Wire": "W15", "Loop": "3. LED/Drive", "From": "TPS61165 [LED+]", "To": "SW2 Selector [COM]", "Rating": "350.9 mA CC Feed (Pre-Enable Interlock)"},
            {"Wire": "W16a", "Loop": "3. LED/Drive", "From": "SW2 [M1 NO]", "To": "MCPCB [M1+ Anode]", "Rating": "6.60 V 12x3S Red+NIR + Ballasts"},
            {"Wire": "W16b", "Loop": "3. LED/Drive", "From": "SW2 [M2 NO]", "To": "MCPCB [M2+ Anode]", "Rating": "6.20 V 18x2S Blue 451 nm Bank"},
            {"Wire": "W17", "Loop": "3. LED/Drive", "From": "MCPCB [Shared LED-]", "To": "TPS61165 [FB / LED-]", "Rating": "0.57 Ohm Low-Side Shunt (0.200 V)"},
        ]
        df_w = pd.DataFrame(wire_rows)
        if loop_filter.startswith("1."):
            df_w = df_w[df_w["Loop"] == "1. Solar"]
        elif loop_filter.startswith("2."):
            df_w = df_w[df_w["Loop"] == "2. Power/Cool"]
        elif loop_filter.startswith("3."):
            df_w = df_w[df_w["Loop"].isin(["3. LED/Drive"])]
        st.dataframe(df_w, use_container_width=True, hide_index=True)

    with tab_svg:
        svg_html = f"""
        <svg viewBox="0 0 880 290" style="width:100%; background:#0f172a; border:1px solid #334155; border-radius:8px;">
          <path d="M165 65 L220 65 M370 65 L430 65 M510 110 L510 155 M430 205 L370 205 M220 205 L165 205" stroke="#38bdf8" stroke-width="2.5" fill="none"/>
          <path d="M590 205 L650 205" stroke="#22c55e" stroke-width="2.5" fill="none"/>
          <rect x="20" y="25" width="145" height="80" rx="8" fill="#172554" stroke="#38bdf8"/><text x="92" y="55" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">5.0 W PV Panel</text><text x="92" y="80" fill="#38bdf8" font-size="11" text-anchor="middle">Vmp=9.0V | NOCT 45°C</text>
          <rect x="220" y="25" width="150" height="80" rx="8" fill="#1e293b" stroke="#22c55e"/><text x="295" y="55" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">CN3791 + Ext Diode</text><text x="295" y="80" fill="#86efac" font-size="11" text-anchor="middle">4.20V | eta 90%</text>
          <rect x="430" y="25" width="175" height="85" rx="8" fill="#1e293b" stroke="#f59e0b"/><text x="517" y="52" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">1S2P INR18650-25R</text><text x="517" y="75" fill="#fde68a" font-size="11" text-anchor="middle">SoC {v_soc*100:.0f}% | Voc {v_oc:.2f}V</text><text x="517" y="94" fill="#94a3b8" font-size="10" text-anchor="middle">DW01A + 2xFS8205A PCM</text>
          <rect x="430" y="155" width="175" height="90" rx="8" fill="#1e293b" stroke="#ef4444"/><text x="517" y="182" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">TPS61165 + SW2</text><text x="517" y="205" fill="#fca5a5" font-size="11" text-anchor="middle">{op['v_rail_v']:.1f}V | {i_cmd_eff*1000:.1f}mA</text><text x="517" y="226" fill="#94a3b8" font-size="10" text-anchor="middle">I_pk {op['i_peak_a']:.2f}A (&lt;=0.96A)</text>
          <rect x="220" y="155" width="150" height="90" rx="8" fill="#162032" stroke="#e2e8f0"/><text x="295" y="182" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">Shared Al MCPCB</text><text x="295" y="206" fill="#38bdf8" font-size="11" text-anchor="middle">{'Red+NIR 12x3S' if v_mode=='mode1' else 'Blue 18x2S 451nm'}</text><text x="295" y="226" fill="#94a3b8" font-size="10" text-anchor="middle">60g Heatsink + NTC</text>
          <rect x="20" y="155" width="145" height="90" rx="8" fill="#1e1b4b" stroke="#a855f7"/><text x="92" y="185" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">Target Surface</text><text x="92" y="208" fill="#d8b4fe" font-size="11" text-anchor="middle">z = {v_z} mm | 40x40mm</text><text x="92" y="228" fill="#94a3b8" font-size="10" text-anchor="middle">In Air (Non-Contact)</text>
          <rect x="650" y="155" width="200" height="90" rx="8" fill="#1e293b" stroke="#38bdf8"/><text x="750" y="182" fill="#f8fafc" font-size="13" font-weight="bold" text-anchor="middle">TPS61023 + 4010 Fan</text><text x="750" y="206" fill="#38bdf8" font-size="11" text-anchor="middle">+ Predictive MPC Loop</text><text x="750" y="226" fill="#94a3b8" font-size="10" text-anchor="middle">5.0V Aux | H_p = 20s</text>
        </svg>"""
        st.markdown(svg_html, unsafe_allow_html=True)

# =============================================================================
# PAGE 3 — OPTICAL SIMULATION
# =============================================================================
elif page == PAGES[2]:
    st.header("Optical Finite-Array Simulation (660 / 850 / 451 nm)")
    col1, col2, col3, col4 = st.columns(4)
    mode_o = col1.selectbox("Wavelength Mode", ["mode1", "mode2_blue"])
    arr_o = col2.selectbox("LED Arrangement", ["checkerboard", "striped", "concentric", "symmetric_wavelength"])
    z_o = col3.slider("Working Distance z (mm)", 20.0, 150.0, 50.0, 1.0)
    p_o = col4.slider("LED Pitch (mm)", 4.5, 16.0, 8.0, 0.25)

    col5, col6, col7 = st.columns(3)
    i_o = col5.slider("Total Drive Current (mA)", 70.2, 350.9, 350.9, 1.0) / 1000.0
    m_sz = col6.slider("Target Mask Width (mm)", 20.0, 60.0, 40.0, 5.0)
    h_tgt = col7.slider("Research Fluence Target (J/cm²)", 1.0, 12.0, 4.0, 0.5)

    pos = opt.generate_led_positions(arr_o, pitch_mm=p_o)
    op = elec.evaluate_mode_at_operating_point(mode_o, i_o, batt.v_nom, t_j_c=35.0)
    ev = opt.evaluate_configuration(
        pos, op.get("phi_red_1_w", 0.0), op.get("phi_nir_1_w", 0.0), op.get("phi_blue_1_w", 0.0),
        z_mm=z_o, mask_size_mm=m_sz, grid_n=61
    )
    st_o = ev["stats_mode1"] if mode_o == "mode1" else ev["stats_blue"]
    dur_min = (h_tgt * 1000.0 / max(st_o["mean_irradiance_mw_cm2"], 0.01)) / 60.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Mean Irradiance", f"{st_o['mean_irradiance_mw_cm2']:.2f} mW/cm²")
    k2.metric("Min / Max", f"{st_o['min_irradiance_mw_cm2']:.2f} / {st_o['max_irradiance_mw_cm2']:.2f}")
    k3.metric("Spatial CV (%)", f"{st_o['cv_pct']:.2f}%")
    k4.metric("Uniformity (Min/Max)", f"{st_o['uniformity_min_max']:.3f}")
    k5.metric(f"Time for {h_tgt:.1f} J/cm²", f"{dur_min:.1f} min")

    e_map = ev["e_mode1"] if mode_o == "mode1" else ev["e_blue"]
    fig = px.imshow(
        e_map, x=ev["TX"][0, :], y=ev["TY"][:, 0], origin="lower",
        color_continuous_scale="Turbo", labels={"x": "x (mm)", "y": "y (mm)", "color": "mW/cm²"},
        title=f"Simulated Planar Irradiance Map ({arr_o}, p={p_o} mm, z={z_o} mm)"
    )
    fig.add_shape(type="rect", x0=-m_sz/2, y0=-m_sz/2, x1=m_sz/2, y1=m_sz/2, line=dict(color="white", dash="dash"))
    st.plotly_chart(fig, use_container_width=True)

# =============================================================================
# PAGE 4 — THERMAL SIMULATION
# =============================================================================
elif page == PAGES[3]:
    st.header("Dynamic Thermal & Predictive Control Simulation")
    c1, c2, c3, c4 = st.columns(4)
    t_amb_t = c1.slider("Ambient T_amb (°C)", 15.0, 44.0, 35.0, 0.5)
    strat_t = c2.selectbox("Thermal Control Strategy", list(ith.STRATEGIES), index=4)
    fan_deg = c3.slider("Fan Health Effectiveness (%)", 0, 100, 100, 5) / 100.0
    lat_t = c4.slider("Thermistor Delay (s)", 0, 6, 3, 1)

    res_t = ith.run_episode(
        strategy=strat_t, t_amb_base_c=t_amb_t,
        perturbations=ThermalPlantPerturbations(fan_health=fan_deg, sensor_noise_temp_std_c=0.4, sensor_latency_s=lat_t),
        grid_n=41,
    )
    df_t = res_t["timeseries"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Peak T_j (°C)", f"{res_t['max_t_j_c']:.2f}")
    k2.metric("Peak T_hs (°C)", f"{res_t['max_t_hs_c']:.2f}", f"Limit {ith.t_hs_limit_c} °C")
    k3.metric("Fan Energy (Wh)", f"{res_t['fan_energy_wh']:.4f}")
    k4.metric("Outcome", res_t["termination_reason"])

    if not res_t["feasible"]:
        st.error(f"Simulated Thermal Constraint Triggered: {res_t['termination_reason']}")

    fig_t = go.Figure()
    fig_t.add_trace(go.Scatter(x=df_t["time_s"]/60.0, y=df_t["t_j_c"], name="Junction T_j (°C)"))
    fig_t.add_trace(go.Scatter(x=df_t["time_s"]/60.0, y=df_t["t_hs_c"], name="Heatsink T_hs (°C)"))
    fig_t.add_trace(go.Scatter(x=df_t["time_s"]/60.0, y=df_t["t_air_c"], name="Enclosure Air T_air (°C)"))
    fig_t.add_hline(y=41.0, line_dash="dash", line_color="red", annotation_text="41.0 °C Research Limit")
    fig_t.update_layout(template="plotly_dark", xaxis_title="Time (min)", yaxis_title="Temperature (°C)")
    st.plotly_chart(fig_t, use_container_width=True)

# =============================================================================
# PAGE 5 — SOLAR & BATTERY SIMULATION
# =============================================================================
elif page == PAGES[4]:
    st.header("NASA POWER 2024 Hyderabad Solar & Battery Scheduling")
    df_yr = load_nasa_hourly()
    rep = em.solar.select_representative_days(df_yr)
    ls0, ls1, df_low5 = em.find_worst_consecutive_low_solar_days(df_yr, 5)

    c1, c2, c3, c4, c5 = st.columns(5)
    scen_s = c1.selectbox("Weather Window", ["Full Year 2024 (8784 h)", f"Clear Peak ({rep['clear_peak_day']})", f"Typical ({rep['median_typical_day']})", f"Overcast P10 ({rep['overcast_p10_day']})", f"5-Day Low Solar ({ls0}..{ls1})"])
    strat_s = c2.selectbox("Scheduler Policy", list(em.STRATEGIES), index=2)
    soc_s = c3.slider("Initial SoC (%)", 25, 100, 60) / 100.0
    cap_s = c4.slider("Battery Capacity Health (%)", 60, 100, 100) / 100.0
    dem_s = c5.slider("Daily Session Demand", 4, 16, 14)

    if scen_s.startswith("Full"):
        df_slice = df_yr
    elif scen_s.startswith("Clear"):
        df_slice = df_yr[df_yr["date"] == rep["clear_peak_day"]]
    elif scen_s.startswith("Typical"):
        df_slice = df_yr[df_yr["date"] == rep["median_typical_day"]]
    elif scen_s.startswith("Overcast"):
        df_slice = df_yr[df_yr["date"] == rep["overcast_p10_day"]]
    else:
        df_slice = df_low5

    df_tr_s, sm_s = em.simulate(df_slice, strategy=strat_s, target_sessions_per_day=dem_s, initial_soc=soc_s, capacity_scale=cap_s)
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Completed Exposures", f"{sm_s['completed_exposures']} / {sm_s['requested_exposures']}")
    k2.metric("Infeasible (En/Th)", f"{sm_s['total_infeasible_exposures']}")
    k3.metric("Min Battery SoC", f"{sm_s['min_soc_pct']:.1f}%")
    k4.metric("Solar Harvest / Curtail", f"{sm_s['solar_harvested_wh']:.1f} / {sm_s['curtailed_energy_wh']:.1f} Wh")
    k5.metric("Energy Autonomy Ratio", f"{sm_s['energy_autonomy_ratio']:.2f}")

    # Plot daily/hourly slice (resample daily if full year for crisp Plotly speed)
    plot_df = df_tr_s if len(df_tr_s) <= 240 else df_tr_s.resample("D", on="timestamp").agg({"soc_next": "min", "e_charge_in_wh": "sum", "e_curtailed_wh": "sum"}).reset_index()
    fig_s = go.Figure()
    fig_s.add_trace(go.Scatter(x=plot_df["timestamp"], y=plot_df["soc_next"]*100.0, name="Min Battery SoC (%)", line=dict(color="#22c55e")))
    fig_s.add_hline(y=20.0, line_dash="dash", line_color="red", annotation_text="20% SoC Reserve")
    fig_s.update_layout(template="plotly_dark", xaxis_title="Timestamp", yaxis_title="Battery SoC (%)")
    st.plotly_chart(fig_s, use_container_width=True)

# =============================================================================
# PAGE 6 — INTEGRATED SIMULATION
# =============================================================================
elif page == PAGES[5]:
    st.header("Integrated Optical-Thermal-Energy Closed-Loop Simulator")
    c1, c2, c3 = st.columns(3)
    cfg_sel = c1.selectbox("Select System Architecture", [
        "A: Baseline (8mm/50mm, Fixed Timer, Const Fan)",
        "B: Optical Optimized (13.25mm/20mm, Fixed Timer, Const Fan)",
        "D: Integrated Opt+Thermal (8mm/50mm, MPC + Adaptive)",
        "E: Integrated Opt+Thermal+Energy (13.25mm/20mm, MPC + Adaptive)",
    ], index=3)
    tamb_i = c2.slider("Clinic Ambient Temperature (°C)", 20.0, 42.0, 35.0, 1.0)
    step_out = c3.checkbox("Inject +30 mm Working-Distance Step @ 3 min", value=True)

    if st.button("Run Simulation", type="primary"):
        is_opt_g = cfg_sel.startswith("B:") or cfg_sel.startswith("E:")
        p_run = 13.248 if is_opt_g else 8.0
        z_run = 20.0 if is_opt_g else 50.0
        strat_run = "constant_active" if (cfg_sel.startswith("A:") or cfg_sel.startswith("B:")) else "integrated_optical_thermal"
        z_prof = np.where(np.arange(3601) < 180.0, z_run, np.minimum(150.0, z_run + (30.0 if step_out else 0.0)))

        res_i = ith.run_episode(
            strategy=strat_run, pitch_mm=p_run, z_nom_mm=z_run, z_profile=z_prof,
            t_amb_base_c=tamb_i, perturbations=ThermalPlantPerturbations(sensor_noise_temp_std_c=0.4, sensor_latency_s=3), grid_n=41
        )
        df_i = res_i["timeseries"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Delivered Fluence", f"{res_i['achieved_fluence_j_cm2']:.3f} J/cm²", f"{res_i['fluence_error_pct']:+.2f}%")
        m2.metric("Peak Heatsink T_hs", f"{res_i['max_t_hs_c']:.2f} °C")
        m3.metric("Battery Energy", f"{res_i['total_battery_energy_wh']:.3f} Wh", f"Fan {res_i['fan_energy_wh']:.3f} Wh")
        m4.metric("Termination Status", res_i["termination_reason"])

        fig_i = go.Figure()
        fig_i.add_trace(go.Scatter(x=df_i["time_s"]/60.0, y=df_i["h_tot_j_cm2"], name="Delivered Fluence (J/cm²)"))
        fig_i.add_trace(go.Scatter(x=df_i["time_s"]/60.0, y=df_i["t_hs_c"], name="Heatsink T_hs (°C)", yaxis="y2"))
        fig_i.update_layout(
            template="plotly_dark", xaxis_title="Time (min)",
            yaxis=dict(title="Fluence (J/cm²)"),
            yaxis2=dict(title="Temp (°C)", overlaying="y", side="right"),
        )
        st.plotly_chart(fig_i, use_container_width=True)
        st.download_button("Export Live Run CSV", df_i.to_csv(index=False).encode(), "lumovita_live_integrated.csv", "text/csv")

# =============================================================================
# PAGE 7 — OPTIMIZATION & RESEARCH RESULTS
# =============================================================================
elif page == PAGES[6]:
    st.header("Offline Optimization, Sensitivity, Faults & Dataset Explorer")
    tab1, tab2, tab3, tab4 = st.tabs(["Configs A–E & Arrangement", "Thermal & Solar Tables", "MC Uncertainty & Rank", "9-Fault Matrix"])
    with tab1:
        df_ae = load_csv_cached("reports/LUMOVITA_FINAL_COMPARISON.csv")
        st.dataframe(df_ae, use_container_width=True)
        st.download_button("Download LUMOVITA_FINAL_COMPARISON.csv", df_ae.to_csv(index=False).encode(), "LUMOVITA_FINAL_COMPARISON.csv")
    with tab2:
        st.subheader("Phase 2B Thermal Comparison")
        st.dataframe(load_csv_cached("reports/LUMOVITA_THERMAL_COMPARISON.csv"), height=220, use_container_width=True)
        st.subheader("Phase 2C Solar & Battery Comparison")
        st.dataframe(load_csv_cached("reports/LUMOVITA_ENERGY_COMPARISON.csv"), height=220, use_container_width=True)
    with tab3:
        df_sp = load_csv_cached("results/csv/phase4_spearman_sensitivity.csv")
        fig_sp = px.bar(df_sp, x="spearman_rho", y="parameter", color="domain", orientation="h", template="plotly_dark", title="Spearman Rank Correlation Sensitivity (NOT Sobol)")
        st.plotly_chart(fig_sp, use_container_width=True)
        st.dataframe(load_csv_cached("reports/LUMOVITA_FINAL_UNCERTAINTY.csv"), use_container_width=True)
    with tab4:
        st.dataframe(load_csv_cached("reports/LUMOVITA_FAULT_ANALYSIS.csv"), use_container_width=True)

# =============================================================================
# PAGE 8 — RESEARCH DOCUMENTATION
# =============================================================================
elif page == PAGES[7]:
    st.header("Mathematical Formulation, Verified References & Model Limitations")
    st.markdown("""
    ### Governing Physics Summary
    * **Boost & LED Electro-Optics:** Shockley + linear series $V_f(I,T_j)$ with conservative TPS61165 peak limit $I_{\\text{peak}} \\le 0.96\\text{ A}$.
    * **Lambertian Optics:** Full 36-emitter finite-array $\\cos^m\\theta / r^2$ superposition across $40\\times 40\\text{ mm}$ planar target mask in air ($m = 1.0$).
    * **Thermal Network:** Coupled 3-node RK4 ODE ($T_j$, $T_{\\text{hs}}$, $T_{\\text{air}}$) with variable forced-air conductance interpolation and $0.4^\\circ\\text{C}$ / $3\\text{ s}$ plant-separated telemetry.
    * **Energy Balance:** Exact hourly Wh conservation across PV NOCT harvesting, curtailment, self-discharge, and session loads.
    """)
    st.subheader("Verified Academic References")
    st.dataframe(load_csv_cached("references/verified_references.csv"), height=250, use_container_width=True)
    st.subheader("Documented Limitations")
    st.markdown((V3_ROOT / "reports" / "LUMOVITA_MODEL_LIMITATIONS.md").read_text(encoding="utf-8"))
