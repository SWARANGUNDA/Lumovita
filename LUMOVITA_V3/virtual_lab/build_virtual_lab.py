"""Builder for LUMOVITA V3.0 Data-Driven Virtual Research Laboratory.

Reads centralized parameters (config/parameters.json) and actual simulation CSV
datasets from reports/ and results/csv/, and compiles a standalone offline-ready
interactive HTML5 application at virtual_lab/lumovita_virtual_lab.html.

Zero hardcoded performance claims or fabricated telemetry.
"""

import json
import sys
from pathlib import Path
import pandas as pd

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters


def build_embedded_payload() -> dict:
    params = load_parameters()
    csv_dir = V3_ROOT / "results" / "csv"
    rep_dir = V3_ROOT / "reports"

    pareto_df = pd.read_csv(csv_dir / "phase3_joint_wavelength_pareto.csv")
    arch_df = pd.read_csv(rep_dir / "LUMOVITA_INTEGRATED_OPTIMIZATION.csv")
    mon_fix = pd.read_csv(csv_dir / "phase3_solar_monthly_fixed.csv")
    mon_adp = pd.read_csv(csv_dir / "phase3_solar_monthly_adaptive.csv")
    mc_opt = pd.read_csv(csv_dir / "phase2a_mc_samples.csv")
    mc_sum = pd.read_csv(rep_dir / "LUMOVITA_FINAL_UNCERTAINTY_SUMMARY.csv")
    therm_comp = pd.read_csv(rep_dir / "LUMOVITA_THERMAL_COMPARISON.csv")

    return {
        "params": params,
        "pareto": pareto_df[["weight_uniformity", "pitch_mm", "working_distance_mm", "max_channel_cv_pct", "m1_mean_mw_cm2", "m1_energy_4j_wh"]].to_dict(orient="records"),
        "arch_stress": arch_df[arch_df["condition"] == "Stress_35C_StepPlus30mm"][["architecture", "max_channel_cv_pct", "max_t_hs_c", "achieved_fluence_j_cm2", "fluence_error_pct", "total_battery_energy_wh", "termination_reason"]].to_dict(orient="records"),
        "solar_monthly_fixed": mon_fix.to_dict(orient="records"),
        "solar_monthly_adaptive": mon_adp.to_dict(orient="records"),
        "mc_irradiance_samples": [round(float(x), 4) for x in mc_opt["m1_mean_mw_cm2"].tolist()],
        "mc_summary": mc_sum[["domain", "metric", "unit", "mean", "std", "p5_0", "p95_0"]].to_dict(orient="records"),
        "thermal_35c": therm_comp[therm_comp["scenario_id"] == "AMB_35C"][["strategy", "max_t_hs_c", "max_t_j_c", "achieved_fluence_j_cm2", "fluence_error_pct", "total_battery_energy_wh", "fan_energy_wh", "termination_reason"]].to_dict(orient="records"),
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LUMOVITA V3.0 — Computational Multiphysics Virtual Research Laboratory</title>
<style>
  :root {
    --bg: #0f172a; --panel: #1e293b; --card: #162032; --border: #334155;
    --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8; --ok: #22c55e;
    --warn: #f59e0b; --danger: #ef4444; --red660: #ef4444; --nir850: #a855f7; --blue451: #3b82f6;
  }
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); line-height: 1.45; }
  header {
    background: linear-gradient(90deg, #0b1324, #172554);
    border-bottom: 1px solid var(--border); padding: 14px 24px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
  }
  header h1 { margin: 0; font-size: 1.15rem; color: #f8fafc; }
  .badge-sim {
    background: rgba(245, 158, 11, 0.16); color: #fbbf24; border: 1px solid #f59e0b;
    padding: 4px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
  }
  .container { max-width: 1480px; margin: 0 auto; padding: 16px 20px; display: grid; gap: 16px; }
  .grid-top { display: grid; grid-template-columns: 360px 1fr; gap: 16px; }
  @media (max-width: 1050px) { .grid-top { grid-template-columns: 1fr; } }
  .panel { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }
  .panel h2 { margin: 0 0 12px 0; font-size: 0.98rem; color: var(--accent); border-bottom: 1px solid var(--border); padding-bottom: 6px; }
  .ctrl-group { margin-bottom: 11px; }
  .ctrl-group label { display: flex; justify-content: space-between; font-size: 0.82rem; color: var(--muted); margin-bottom: 3px; }
  .ctrl-group label span { color: var(--text); font-weight: 600; }
  input[type=range], select { width: 100%; accent-color: var(--accent); background: #0f172a; color: var(--text); border: 1px solid var(--border); border-radius: 5px; padding: 4px 6px; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 14px; }
  .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 9px 11px; }
  .kpi .lbl { font-size: 0.74rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
  .kpi .val { font-size: 1.18rem; font-weight: 700; margin-top: 2px; color: #f8fafc; }
  .kpi .sub { font-size: 0.72rem; color: var(--muted); }
  .status-banner { padding: 9px 12px; border-radius: 8px; font-size: 0.85rem; font-weight: 600; margin-bottom: 12px; border: 1px solid; }
  .st-ok { background: rgba(34, 197, 94, 0.14); border-color: var(--ok); color: #86efac; }
  .st-warn { background: rgba(245, 158, 11, 0.15); border-color: var(--warn); color: #fde68a; }
  .st-fail { background: rgba(239, 68, 68, 0.18); border-color: var(--danger); color: #fca5a5; }
  .vis-row { display: grid; grid-template-columns: 1.35fr 1fr; gap: 14px; }
  @media (max-width: 1100px) { .vis-row { grid-template-columns: 1fr; } }
  canvas { background: #0b1220; border: 1px solid var(--border); border-radius: 8px; width: 100%; display: block; }
  .dash-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
  @media (max-width: 1050px) { .dash-grid { grid-template-columns: 1fr; } }
  table { width: 100%; border-collapse: collapse; font-size: 0.80rem; }
  th, td { border-bottom: 1px solid var(--border); padding: 6px 8px; text-align: left; }
  th { color: var(--accent); font-weight: 600; background: #121c2e; }
  button.btn {
    background: var(--accent); color: #0f172a; font-weight: 700; border: none; padding: 8px 14px;
    border-radius: 6px; cursor: pointer; font-size: 0.83rem;
  }
  button.btn:hover { filter: brightness(1.1); }
  .note-footer { font-size: 0.76rem; color: var(--muted); text-align: center; padding: 8px; }
</style>
</head>
<body>
<header>
  <div>
    <h1>LUMOVITA V3.0 — Computational Multiphysics Virtual Research Laboratory</h1>
    <div style="font-size:0.78rem; color:#94a3b8;">Adaptive Optical Dosimetry • Predictive Thermal Control • NASA POWER 2024 Solar Autonomy</div>
  </div>
  <div style="display:flex; gap:10px; align-items:center;">
    <span class="badge-sim">SIMULATED MODEL OUTPUTS ONLY — NOT A VALIDATED MEDICAL DEVICE</span>
    <button class="btn" onclick="exportSimulationCSV()">Export Live Simulation CSV</button>
  </div>
</header>

<div class="container">
  <div class="grid-top">
    <!-- Left Controls -->
    <div class="panel">
      <h2>Simulation Controls (Parameters.json Driven)</h2>
      <div class="ctrl-group">
        <label>Wavelength Operating Mode</label>
        <select id="ctrl_mode" onchange="updateAll()">
          <option value="mode1">Mode 1: Dual 660 nm Red (18) + 850 nm NIR (18)</option>
          <option value="mode2_blue">Mode 2: Narrow-Band 451 nm Blue (36)</option>
        </select>
      </div>
      <div class="ctrl-group">
        <label>Array Geometry Preset</label>
        <select id="ctrl_geom" onchange="updateAll()">
          <option value="8.0">Nominal Checkerboard (pitch 8.0 mm)</option>
          <option value="9.814">Wavelength-Fair Balanced (pitch 9.814 mm)</option>
        </select>
      </div>
      <div class="ctrl-group">
        <label>Working Distance z (mm) <span id="lbl_z">50 mm</span></label>
        <input type="range" id="ctrl_z" min="20" max="150" step="1" value="50" oninput="updateAll()">
      </div>
      <div class="ctrl-group">
        <label>TPS61165 Current Command (mA) <span id="lbl_i">350.9 mA</span></label>
        <input type="range" id="ctrl_i" min="70" max="351" step="1" value="351" oninput="updateAll()">
      </div>
      <div class="ctrl-group">
        <label>Ambient Temperature T_amb (°C) <span id="lbl_tamb">25.0 °C</span></label>
        <input type="range" id="ctrl_tamb" min="15" max="45" step="0.5" value="25" oninput="updateAll()">
      </div>
      <div class="ctrl-group">
        <label>Battery State of Charge SoC (%) <span id="lbl_soc">85 %</span></label>
        <input type="range" id="ctrl_soc" min="10" max="100" step="1" value="85" oninput="updateAll()">
      </div>
      <div class="ctrl-group">
        <label>Solar Plane Irradiance G (W/m²) <span id="lbl_g">750 W/m²</span></label>
        <input type="range" id="ctrl_g" min="0" max="1000" step="25" value="750" oninput="updateAll()">
      </div>
      <div class="ctrl-group">
        <label>Cooling Fan Operating Condition</label>
        <select id="ctrl_fan" onchange="updateAll()">
          <option value="auto">Adaptive Predictive PWM Control</option>
          <option value="full">Constant 100% Active Cooling</option>
          <option value="passive">Passive Cooling Only (Fan OFF)</option>
          <option value="degraded">Degraded Fan (50% Effectiveness)</option>
          <option value="fail">Complete Fan Failure / Stall (0%)</option>
        </select>
      </div>
      <div class="ctrl-group">
        <label>Research Fluence Target (J/cm²) <span id="lbl_h">4.0 J/cm²</span></label>
        <input type="range" id="ctrl_h" min="1.0" max="12.0" step="0.5" value="4.0" oninput="updateAll()">
      </div>
      <div style="font-size:0.74rem; color:#94a3b8; margin-top:8px;">
        Note: Target fluence represents incident surface exposure in air for research benchmarking — never a clinical prescription.
      </div>
    </div>

    <!-- Right Live Virtual Hardware + KPIs + Spatial Map -->
    <div class="panel">
      <h2>Live Virtual Device & Multiphysics Response</h2>
      <div id="status_banner" class="status-banner st-ok">FEASIBLE — Operating within TPS61165, Battery Reserve &amp; Research Thermal Constraints</div>
      <div class="kpi-grid">
        <div class="kpi"><div class="lbl">Mean Irradiance</div><div class="val" id="k_irrad">—</div><div class="sub" id="k_irrad_sub">—</div></div>
        <div class="kpi"><div class="lbl">Spatial Uniformity</div><div class="val" id="k_cv">—</div><div class="sub" id="k_minmax">—</div></div>
        <div class="kpi"><div class="lbl">Exposure Duration</div><div class="val" id="k_time">—</div><div class="sub" id="k_fluence_sub">—</div></div>
        <div class="kpi"><div class="lbl">LED Junction T_j</div><div class="val" id="k_tj">—</div><div class="sub">Limit 85.0 °C</div></div>
        <div class="kpi"><div class="lbl">MCPCB / Heatsink T_hs</div><div class="val" id="k_ths">—</div><div class="sub">Research Cap 41.0 °C</div></div>
        <div class="kpi"><div class="lbl">Battery Draw / I_pk</div><div class="val" id="k_pwr">—</div><div class="sub" id="k_ipk">—</div></div>
        <div class="kpi"><div class="lbl">Session Battery Energy</div><div class="val" id="k_esess">—</div><div class="sub" id="k_vbat">—</div></div>
        <div class="kpi"><div class="lbl">Solar Harvest Power</div><div class="val" id="k_psol">—</div><div class="sub" id="k_fanpwm">—</div></div>
      </div>

      <div class="vis-row">
        <div>
          <div style="font-size:0.82rem; color:#94a3b8; margin-bottom:4px;">Interactive Hardware Schematic &amp; Live Bus Telemetry</div>
          <svg id="hw_svg" viewBox="0 0 680 310" style="width:100%; background:#0b1220; border:1px solid #334155; border-radius:8px;">
            <!-- Bus wiring -->
            <path d="M 135 55 L 200 55" stroke="#38bdf8" stroke-width="2.5" fill="none"/>
            <path d="M 330 55 L 390 55" stroke="#22c55e" stroke-width="2.5" fill="none"/>
            <path d="M 465 95 L 465 135" stroke="#f59e0b" stroke-width="2.5" fill="none"/>
            <path d="M 390 175 L 330 175" stroke="#ef4444" stroke-width="2.5" fill="none"/>
            <path d="M 200 175 L 145 175" stroke="#ef4444" stroke-width="2.5" fill="none"/>
            <path d="M 465 215 L 465 245 L 330 245" stroke="#38bdf8" stroke-width="2" fill="none"/>
            <path d="M 135 245 L 200 245" stroke="#a855f7" stroke-width="2" stroke-dasharray="4 3" fill="none"/>

            <!-- Solar Panel -->
            <rect x="15" y="20" width="120" height="72" rx="7" fill="#172554" stroke="#38bdf8" stroke-width="1.5"/>
            <text x="75" y="42" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">5W PV Panel</text>
            <text id="svg_pv" x="75" y="60" fill="#38bdf8" font-size="10" text-anchor="middle">0.00 W @ 9V</text>
            <text x="75" y="77" fill="#94a3b8" font-size="9" text-anchor="middle">NOCT Temp Derated</text>

            <!-- CN3791 -->
            <rect x="200" y="20" width="130" height="72" rx="7" fill="#1e293b" stroke="#22c55e" stroke-width="1.5"/>
            <text x="265" y="42" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">CN3791 MPPT</text>
            <text x="265" y="59" fill="#86efac" font-size="9.5" text-anchor="middle">4.20 V CC/CV (90%)</text>
            <text x="265" y="75" fill="#94a3b8" font-size="9" text-anchor="middle">I_chg &lt;= 1.0 A</text>

            <!-- 1S2P Battery -->
            <rect x="390" y="20" width="150" height="75" rx="7" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
            <text x="465" y="40" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">1S2P INR18650-25R</text>
            <text id="svg_bat" x="465" y="58" fill="#fde68a" font-size="10" text-anchor="middle">SoC 85% | 3.98 V</text>
            <text x="465" y="76" fill="#94a3b8" font-size="9" text-anchor="middle">18.0 Wh Nom | 2xFS8205A PCM</text>

            <!-- TPS61165 Driver -->
            <rect x="390" y="135" width="150" height="80" rx="7" fill="#1e293b" stroke="#ef4444" stroke-width="1.5"/>
            <text x="465" y="156" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">TPS61165 CC Boost</text>
            <text id="svg_drv" x="465" y="175" fill="#fca5a5" font-size="10" text-anchor="middle">350.9 mA | I_pk 0.72 A</text>
            <text x="465" y="193" fill="#94a3b8" font-size="9" text-anchor="middle">I_LIM &gt;= 0.96 A | 1.2 MHz</text>

            <!-- 6x6 LED Array -->
            <rect x="195" y="128" width="140" height="92" rx="7" fill="#162032" stroke="#f8fafc" stroke-width="1.4"/>
            <text x="265" y="144" fill="#e2e8f0" font-size="10.5" font-weight="bold" text-anchor="middle">36-LED MCPCB Matrix</text>
            <g id="svg_leds"></g>

            <!-- Target Plane -->
            <rect x="15" y="135" width="130" height="80" rx="7" fill="#1e1b4b" stroke="#a855f7" stroke-width="1.5"/>
            <text x="80" y="158" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">Target Plane (Air)</text>
            <text id="svg_tgt" x="80" y="177" fill="#d8b4fe" font-size="10" text-anchor="middle">z = 50 mm | 40x40mm</text>
            <text id="svg_irr" x="80" y="195" fill="#94a3b8" font-size="9.5" text-anchor="middle">5.87 mW/cm²</text>

            <!-- Control System -->
            <rect x="15" y="232" width="125" height="62" rx="7" fill="#1e293b" stroke="#a855f7" stroke-width="1.5"/>
            <text x="77" y="253" fill="#e2e8f0" font-size="10.5" font-weight="bold" text-anchor="middle">MPC + Dosimetry</text>
            <text id="svg_mpc" x="77" y="272" fill="#d8b4fe" font-size="9.2" text-anchor="middle">H_p = 20 s | Trapz H(t)</text>

            <!-- Fan + TPS61023 -->
            <rect x="200" y="232" width="140" height="62" rx="7" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
            <text x="270" y="252" fill="#e2e8f0" font-size="10.5" font-weight="bold" text-anchor="middle">TPS61023 + 4010 Fan</text>
            <text id="svg_fan" x="270" y="271" fill="#38bdf8" font-size="9.5" text-anchor="middle">PWM 0% | 0.00 W</text>
          </svg>
        </div>

        <div>
          <div style="font-size:0.82rem; color:#94a3b8; margin-bottom:4px;">Live 2D Optical Irradiance Heatmap (60×60 mm, 40×40 mm Dashed Target)</div>
          <canvas id="cv_heatmap" width="320" height="290"></canvas>
        </div>
      </div>
    </div>
  </div>

  <!-- Live Thermal Transient + Research Dashboard -->
  <div class="dash-grid">
    <div class="panel">
      <h2>Live Simulated 3-Node Thermal Trajectory (20 min Run at Current Settings)</h2>
      <canvas id="cv_thermal" width="620" height="240"></canvas>
    </div>

    <div class="panel">
      <h2>Architecture Comparison Under Stress (35°C Ambient + 30 mm Step) — CSV Data</h2>
      <div style="overflow-x:auto;">
        <table id="tbl_arch"><thead><tr><th>Architecture</th><th>Max Ch CV%</th><th>Peak T_hs</th><th>Fluence Err</th><th>Energy (Wh)</th><th>Outcome</th></tr></thead><tbody></tbody></table>
      </div>
    </div>

    <div class="panel">
      <h2>NASA POWER 2024 Monthly Solar SoC &amp; Curtailment (12 Sessions/Day) — CSV Data</h2>
      <canvas id="cv_solar" width="620" height="240"></canvas>
    </div>

    <div class="panel">
      <h2>Joint Wavelength-Fair Pareto Trade-Off &amp; MC Uncertainty (N=1000) — CSV Data</h2>
      <div class="vis-row" style="grid-template-columns:1fr 1fr;">
        <canvas id="cv_pareto" width="300" height="230"></canvas>
        <canvas id="cv_mc" width="300" height="230"></canvas>
      </div>
    </div>
  </div>

  <div class="panel">
    <h2>Consolidated Final Uncertainty Benchmarks (Assumed Spreads — Derived Directly From CSV)</h2>
    <div style="overflow-x:auto;">
      <table id="tbl_mc"><thead><tr><th>Domain</th><th>Metric</th><th>Unit</th><th>Mean ± Std</th><th>5th–95th Percentile Interval</th></tr></thead><tbody></tbody></table>
    </div>
  </div>

  <div class="note-footer">
    LUMOVITA V3.0 Virtual Laboratory | Source: Centralized parameters.json &amp; Verified Simulation CSVs | Research Benchmarking Only — No Physical or Clinical Validation Claimed
  </div>
</div>

<script>
const V3_DATA = __EMBEDDED_JSON__;
const P = V3_DATA.params;
let lastLiveTrace = [];

function ledVf(ch, iBranch, tj) {
  const L = P.leds[ch];
  const vt = 0.02585;
  const n = 2.0;
  const ir = L.i_ref_a.value, vr = L.v_f_ref_v.value, rs = L.r_s_ohm.value;
  const iSaf = Math.max(iBranch, 1e-4);
  const dvLog = n * vt * Math.log(iSaf / ir);
  const dvRs = rs * (iSaf - ir);
  const dvT = L.dvf_dt_v_per_c.value * (tj - 25.0);
  return Math.max(1.0, vr + dvLog + dvRs + dvT);
}

function ledPhi(ch, iBranch, tj) {
  const L = P.leds[ch];
  const vf = ledVf(ch, iBranch, tj);
  const pEl = vf * iBranch;
  const wpeRef = L.phi_e_ref_w.value / (L.v_f_ref_v.value * L.i_ref_a.value);
  const ratio = Math.min(1.0, iBranch / L.i_ref_a.value);
  const lowF = L.wpe_low_current_factor.value + (1.0 - L.wpe_low_current_factor.value) * ratio;
  const droop = Math.max(0.5, 1.0 - L.thermal_droop_per_c.value * (tj - 25.0));
  const wpe = Math.min(0.95, wpeRef * lowF * droop);
  return [pEl, pEl * wpe, wpe];
}

function tpsLoss(vIn, vOut, iOut) {
  const T = P.drivers.tps61165;
  const rds = vIn <= 3.15 ? T.rds_on_3v0_ohm.value : T.rds_on_3v6_ohm.value;
  const d = Math.max(0.05, Math.min(0.90, 1.0 - vIn / vOut));
  const iL = iOut / (1.0 - d);
  const di = (vIn * d) / (T.inductor_l_h.value * T.f_sw_hz.value);
  const iPk = iL + 0.5 * di;
  const pSw = iL * iL * (rds * d + T.inductor_dcr_ohm.value);
  const pDiode = T.diode_ss34_vf_v.value * iOut;
  const pTr = 0.5 * vOut * iL * T.f_sw_hz.value * T.t_sw_overlap_s.value;
  const pQ = T.i_q_switching_a.value * vIn;
  const pLoss = pSw + pDiode + pTr + pQ;
  const pOut = vOut * iOut;
  const pIn = pOut + pLoss;
  return { pIn, pLoss, iPk, eta: pOut / Math.max(pIn, 1e-6) };
}

function vOcFromSoc(soc) {
  const s = [0, 0.05, 0.10, 0.20, 0.35, 0.50, 0.70, 0.85, 0.95, 1.0];
  const v = [2.50, 3.00, 3.25, 3.44, 3.55, 3.65, 3.82, 3.98, 4.12, 4.20];
  const x = Math.max(0, Math.min(1, soc));
  for (let i = 0; i < s.length - 1; i++) {
    if (x <= s[i + 1]) {
      return v[i] + ((x - s[i]) / (s[i + 1] - s[i])) * (v[i + 1] - v[i]);
    }
  }
  return 4.20;
}

function generateCheckerboard(pitchMm) {
  const red = [], nir = [], all = [];
  for (let r = 0; r < 6; r++) {
    for (let c = 0; c < 6; c++) {
      const x = (c - 2.5) * pitchMm, y = (r - 2.5) * pitchMm;
      all.push([x, y, ((r + c) % 2 === 0) ? "R" : "N"]);
      if ((r + c) % 2 === 0) red.push([x, y]);
      else nir.push([x, y]);
    }
  }
  return { red, nir, all };
}

function computeIrradianceGrid(posList, phi1, zMm, spanMm = 60.0, nGrid = 31) {
  const step = spanMm / (nGrid - 1);
  const zCm = zMm * 0.1;
  const vals = new Float64Array(nGrid * nGrid);
  const half = 20.0;
  let sumM = 0, cntM = 0, minM = 1e9, maxM = 0, sqM = 0;
  for (let iy = 0; iy < nGrid; iy++) {
    const y = -spanMm / 2 + iy * step;
    for (let ix = 0; ix < nGrid; ix++) {
      const x = -spanMm / 2 + ix * step;
      let e = 0.0;
      for (let k = 0; k < posList.length; k++) {
        const dx = (x - posList[k][0]) * 0.1;
        const dy = (y - posList[k][1]) * 0.1;
        const r2 = dx * dx + dy * dy + zCm * zCm;
        const r = Math.sqrt(r2);
        const cosT = zCm / r;
        // m = 1.0 Lambertian (120 deg FWHM): E = 1000 * Phi * (2 / (2 * pi * r^2)) * cosT = 1000 * Phi * cosT / (pi * r^2)
        e += 1000.0 * phi1 * (cosT / (Math.PI * r2));
      }
      vals[iy * nGrid + ix] = e;
      if (Math.abs(x) <= half && Math.abs(y) <= half) {
        sumM += e; cntM++; if (e < minM) minM = e; if (e > maxM) maxM = e;
      }
    }
  }
  const meanM = sumM / Math.max(1, cntM);
  for (let iy = 0; iy < nGrid; iy++) {
    const y = -spanMm / 2 + iy * step;
    for (let ix = 0; ix < nGrid; ix++) {
      const x = -spanMm / 2 + ix * step;
      if (Math.abs(x) <= half && Math.abs(y) <= half) {
        const d = vals[iy * nGrid + ix] - meanM;
        sqM += d * d;
      }
    }
  }
  const stdM = Math.sqrt(sqM / Math.max(1, cntM));
  return { vals, nGrid, meanM, minM, maxM, cvPct: (stdM / Math.max(meanM, 1e-9)) * 100.0, minMax: minM / Math.max(maxM, 1e-9) };
}

function updateAll() {
  const mode = document.getElementById("ctrl_mode").value;
  const pitchMm = parseFloat(document.getElementById("ctrl_geom").value);
  const zMm = parseFloat(document.getElementById("ctrl_z").value);
  const iCmdMa = parseFloat(document.getElementById("ctrl_i").value);
  const tAmb = parseFloat(document.getElementById("ctrl_tamb").value);
  const socPct = parseFloat(document.getElementById("ctrl_soc").value);
  const gSol = parseFloat(document.getElementById("ctrl_g").value);
  const fanCond = document.getElementById("ctrl_fan").value;
  const hTarget = parseFloat(document.getElementById("ctrl_h").value);

  document.getElementById("lbl_z").textContent = zMm.toFixed(0) + " mm";
  document.getElementById("lbl_i").textContent = iCmdMa.toFixed(1) + " mA";
  document.getElementById("lbl_tamb").textContent = tAmb.toFixed(1) + " °C";
  document.getElementById("lbl_soc").textContent = socPct.toFixed(0) + " %";
  document.getElementById("lbl_g").textContent = gSol.toFixed(0) + " W/m²";
  document.getElementById("lbl_h").textContent = hTarget.toFixed(1) + " J/cm²";

  const iCmd = iCmdMa / 1000.0;
  const soc = socPct / 100.0;
  const vOc = vOcFromSoc(soc);

  // Fan effectiveness & PWM selection
  let fanHealth = 1.0, uFan = 0.0;
  if (fanCond === "full") uFan = 1.0;
  else if (fanCond === "passive") uFan = 0.0;
  else if (fanCond === "degraded") { fanHealth = 0.5; uFan = 1.0; }
  else if (fanCond === "fail") { fanHealth = 0.0; uFan = 0.0; }
  else { // Adaptive predictive heuristic matching two-tier threshold
    if (tAmb >= 36.5) uFan = 1.0;
    else if (tAmb >= 31.5) uFan = 0.45 + 0.55 * ((tAmb - 31.5) / 5.0);
    else uFan = 0.0;
  }

  const pFanMax = P.thermal_network.fan_voltage_v.value * P.thermal_network.fan_current_a.value;
  const etaAux = P.drivers.aux_fan_tps61023.efficiency.value;
  const pFanLoad = (uFan > 0 && fanHealth > 0) ? pFanMax * Math.pow(uFan, P.phase2b.fan_power_exponent.value) : 0.0;
  const pFanBatt = pFanLoad / etaAux;
  const pFanLoss = pFanBatt - pFanLoad;

  // Simulate 20 min thermal transient (dt=1s Euler sub-stepped) with feedback at t=final
  const tn = P.thermal_network;
  const uEff = Math.min(1.2, uFan * fanHealth);
  const blend = Math.pow(uEff, P.phase2b.cooling_convection_exponent.value);
  const gHs = (1 / tn.r_hs_air_passive_k_per_w.value) + ((1 / tn.r_hs_air_active_k_per_w.value) - (1 / tn.r_hs_air_passive_k_per_w.value)) * blend;
  const gAa = (1 / tn.r_air_amb_passive_k_per_w.value) + ((1 / tn.r_air_amb_active_k_per_w.value) - (1 / tn.r_air_amb_passive_k_per_w.value)) * blend;
  const gHe = (1 / 12.0) + ((1 / 4.5) - (1 / 12.0)) * blend;
  const rJhs = tn.r_tim_k_per_w.value + (mode === "mode1"
    ? 1.0 / (18 / P.leds.red_660.r_th_js_real_k_per_w.value + 18 / P.leds.nir_850.r_th_js_real_k_per_w.value)
    : P.leds.blue_450.r_th_js_real_k_per_w.value / 36.0);
  const gJ = 1.0 / rJhs;

  let tj = tAmb, ths = tAmb, tair = tAmb;
  let lastOp = null;
  lastLiveTrace = [];
  for (let sec = 0; sec <= 1200; sec += 2) {
    let pLed = 0, pThLed = 0, pBal = 0;
    const vRail = mode === "mode1" ? P.drivers.mode1_boost_v_out_v.value : P.drivers.mode2_blue_boost_v_out_v.value;
    if (mode === "mode1") {
      const ib = iCmd / 12.0;
      const [pr, phir] = ledPhi("red_660", ib, tj);
      const [pn, phin] = ledPhi("nir_850", ib, tj);
      pLed = 18 * (pr + pn); pThLed = pLed - 18 * (phir + phin);
      pBal = 6 * Math.max(0, vRail - 3 * ledVf("red_660", ib, tj)) * ib + 6 * Math.max(0, vRail - 3 * ledVf("nir_850", ib, tj)) * ib;
    } else {
      const ib = iCmd / 18.0;
      const [pb, phib] = ledPhi("blue_450", ib, tj);
      pLed = 36 * pb; pThLed = pLed - 36 * phib;
      pBal = 18 * Math.max(0, vRail - 2 * ledVf("blue_450", ib, tj)) * ib;
    }
    const vBatt = Math.max(2.5, vOc - 0.8 * 0.04);
    const tl = tpsLoss(vBatt, vRail, iCmd);
    const pEncl = tl.pLoss + pBal + P.drivers.tps61165.v_ref_v.value * iCmd + pFanLoss;
    lastOp = { pLed, pBatt: tl.pIn + pFanBatt, vBatt, iPk: tl.iPk, eta: tl.eta, pThLed, pEncl };
    if (sec % 10 === 0) lastLiveTrace.push({ t_min: sec / 60, tj, ths, tair });

    for (let s = 0; s < 4; s++) {
      const dt = 0.5;
      const dtj = (pThLed - gJ * (tj - ths)) / tn.c_th_j_j_per_k.value;
      const dths = (gJ * (tj - ths) - gHs * (ths - tAmb) - gHe * (ths - tair)) / tn.c_th_hs_j_per_k.value;
      const dtair = (pEncl + gHe * (ths - tair) - gAa * (tair - tAmb)) / tn.c_th_air_j_per_k.value;
      tj += dt * dtj; ths += dt * dths; tair += dt * dtair;
    }
  }

  // Compute optical map at operating T_j (after thermal settle)
  const pos = generateCheckerboard(pitchMm);
  let meanIrr = 0, subStr = "", mapObj = null;
  if (mode === "mode1") {
    const [, phiR] = ledPhi("red_660", iCmd / 12.0, tj);
    const [, phiN] = ledPhi("nir_850", iCmd / 12.0, tj);
    const mR = computeIrradianceGrid(pos.red, phiR, zMm);
    const mN = computeIrradianceGrid(pos.nir, phiN, zMm);
    const comb = new Float64Array(mR.vals.length);
    for (let i = 0; i < comb.length; i++) comb[i] = mR.vals[i] + mN.vals[i];
    // Recompute mask stats on combined
    const nG = mR.nGrid, step = 60.0 / (nG - 1);
    let s = 0, c = 0, mn = 1e9, mx = 0, sq = 0;
    for (let iy = 0; iy < nG; iy++) for (let ix = 0; ix < nG; ix++) {
      const x = -30 + ix * step, y = -30 + iy * step;
      if (Math.abs(x) <= 20 && Math.abs(y) <= 20) { const v = comb[iy * nG + ix]; s += v; c++; if (v < mn) mn = v; if (v > mx) mx = v; }
    }
    const mean = s / c;
    for (let iy = 0; iy < nG; iy++) for (let ix = 0; ix < nG; ix++) {
      const x = -30 + ix * step, y = -30 + iy * step;
      if (Math.abs(x) <= 20 && Math.abs(y) <= 20) sq += (comb[iy * nG + ix] - mean) ** 2;
    }
    meanIrr = mean;
    mapObj = { vals: comb, nGrid: nG, meanM: mean, minM: mn, maxM: mx, cvPct: (Math.sqrt(sq / c) / mean) * 100, minMax: mn / mx };
    subStr = `Red ${mR.meanM.toFixed(2)} + NIR ${mN.meanM.toFixed(2)}`;
  } else {
    const [, phiB] = ledPhi("blue_450", iCmd / 18.0, tj);
    mapObj = computeIrradianceGrid(pos.all.map(p => [p[0], p[1]]), phiB, zMm);
    meanIrr = mapObj.meanM;
    subStr = `451 nm Blue Only`;
  }

  const durMin = (hTarget * 1000.0 / Math.max(meanIrr, 0.01)) / 60.0;
  const eSessWh = lastOp.pBatt * (durMin / 60.0);

  // Solar power
  const sh = P.solar_harvester;
  const tCell = tAmb + gSol * ((sh.panel_noct_c.value - 20.0) / 800.0);
  const pPv = gSol >= 20 ? Math.max(0, sh.panel_p_mp_stc_w.value * (gSol / 1000.0) * (1.0 - sh.panel_gamma_per_c.value * (tCell - 25.0)) * sh.cn3791_efficiency.value) : 0.0;

  // Constraints check
  const warns = [];
  let feasible = true;
  if (ths > 41.0) { warns.push(`Heatsink T_hs=${ths.toFixed(1)}°C > 41.0°C`); feasible = false; }
  if (tj > 85.0) { warns.push(`Junction T_j=${tj.toFixed(1)}°C > 85.0°C`); feasible = false; }
  if (lastOp.iPk > 0.96) warns.push(`TPS61165 I_pk=${lastOp.iPk.toFixed(2)}A > 0.96A I_LIM`);
  if (soc < 0.20) { warns.push(`Battery SoC=${socPct}% < 20% reserve`); feasible = false; }
  if (durMin > 60.0) { warns.push(`Duration ${durMin.toFixed(1)} min > 60 min timeout`); feasible = false; }

  const ban = document.getElementById("status_banner");
  if (!feasible) { ban.className = "status-banner st-fail"; ban.textContent = "INFEASIBLE OPERATING POINT — " + warns.join(" | "); }
  else if (warns.length > 0) { ban.className = "status-banner st-warn"; ban.textContent = "WARNING (DERATING NEEDED) — " + warns.join(" | "); }
  else { ban.className = "status-banner st-ok"; ban.textContent = "FEASIBLE (SIMULATED) — Within TPS61165 I_LIM, SoC Reserve & 41.0°C Research Constraints"; }

  // Update KPIs & SVG
  document.getElementById("k_irrad").textContent = meanIrr.toFixed(2) + " mW/cm²";
  document.getElementById("k_irrad_sub").textContent = subStr;
  document.getElementById("k_cv").textContent = mapObj.cvPct.toFixed(2) + " %";
  document.getElementById("k_minmax").textContent = "Min/Max = " + mapObj.minMax.toFixed(3);
  document.getElementById("k_time").textContent = durMin.toFixed(1) + " min";
  document.getElementById("k_fluence_sub").textContent = `Target ${hTarget.toFixed(1)} J/cm²`;
  document.getElementById("k_tj").textContent = tj.toFixed(1) + " °C";
  document.getElementById("k_ths").textContent = ths.toFixed(1) + " °C";
  document.getElementById("k_pwr").textContent = lastOp.pBatt.toFixed(2) + " W";
  document.getElementById("k_ipk").textContent = `I_pk=${lastOp.iPk.toFixed(2)}A | eta ${(lastOp.eta * 100).toFixed(0)}%`;
  document.getElementById("k_esess").textContent = eSessWh.toFixed(3) + " Wh";
  document.getElementById("k_vbat").textContent = `V_oc = ${vOc.toFixed(2)} V`;
  document.getElementById("k_psol").textContent = pPv.toFixed(2) + " W";
  document.getElementById("k_fanpwm").textContent = `Fan PWM ${(uFan * 100).toFixed(0)}% (${pFanBatt.toFixed(2)}W)`;

  document.getElementById("svg_pv").textContent = `${pPv.toFixed(2)} W (${gSol} W/m²)`;
  document.getElementById("svg_bat").textContent = `SoC ${socPct}% | ${vOc.toFixed(2)} V`;
  document.getElementById("svg_drv").textContent = `${iCmdMa.toFixed(0)} mA | I_pk ${lastOp.iPk.toFixed(2)} A`;
  document.getElementById("svg_tgt").textContent = `z = ${zMm} mm | 40x40mm`;
  document.getElementById("svg_irr").textContent = `${meanIrr.toFixed(2)} mW/cm² (CV ${mapObj.cvPct.toFixed(1)}%)`;
  document.getElementById("svg_fan").textContent = `PWM ${(uFan * 100).toFixed(0)}% | ${pFanBatt.toFixed(2)} W`;

  // Render LED matrix inside SVG
  const gLeds = document.getElementById("svg_leds");
  gLeds.innerHTML = "";
  for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) {
    const cx = 212 + c * 21, cy = 154 + r * 11.5;
    const isRed = (r + c) % 2 === 0;
    const col = mode === "mode2_blue" ? "#3b82f6" : (isRed ? "#ef4444" : "#a855f7");
    const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    dot.setAttribute("cx", cx); dot.setAttribute("cy", cy); dot.setAttribute("r", 3.6);
    dot.setAttribute("fill", col);
    gLeds.appendChild(dot);
  }

  drawHeatmap(mapObj);
  drawThermalCurve();
}

function drawHeatmap(mapObj) {
  const cv = document.getElementById("cv_heatmap"), ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);
  const pad = 28, sz = Math.min(W - pad * 2 - 48, H - pad * 2);
  const ox = 20, oy = 18;
  const n = mapObj.nGrid, cw = sz / n;
  const vmax = Math.max(mapObj.maxM, 1.0);
  for (let iy = 0; iy < n; iy++) for (let ix = 0; ix < n; ix++) {
    const f = Math.min(1, mapObj.vals[(n - 1 - iy) * n + ix] / vmax);
    const r = Math.round(25 + 225 * Math.pow(f, 0.85));
    const g = Math.round(45 + 140 * Math.pow(f, 1.7));
    const b = Math.round(140 * (1 - f) + 30);
    ctx.fillStyle = `rgb(${r},${g},${b})`;
    ctx.fillRect(ox + ix * cw, oy + iy * cw, cw + 0.8, cw + 0.8);
  }
  // 40x40 mm target dashed box inside 60x60 mm plane -> 1/6 to 5/6
  ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.6; ctx.setLineDash([4, 3]);
  ctx.strokeRect(ox + sz / 6, oy + sz / 6, sz * 2 / 3, sz * 2 / 3);
  ctx.setLineDash([]);
  ctx.fillStyle = "#e2e8f0"; ctx.font = "11px sans-serif";
  ctx.fillText("60x60 mm Plane | Dashed: 40x40 mm Target", ox, oy + sz + 16);
  // Colorbar
  const bx = ox + sz + 14;
  for (let y = 0; y < sz; y++) {
    const f = 1 - y / sz;
    ctx.fillStyle = `rgb(${Math.round(25 + 225 * Math.pow(f, 0.85))},${Math.round(45 + 140 * Math.pow(f, 1.7))},${Math.round(140 * (1 - f) + 30)})`;
    ctx.fillRect(bx, oy + y, 12, 2);
  }
  ctx.fillText(vmax.toFixed(1), bx + 16, oy + 10);
  ctx.fillText("mW/cm²", bx + 14, oy + 24);
  ctx.fillText("0.0", bx + 16, oy + sz);
}

function drawThermalCurve() {
  const cv = document.getElementById("cv_thermal"), ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height;
  ctx.clearRect(0, 0, W, H);
  const padL = 48, padR = 20, padT = 18, padB = 30;
  const pw = W - padL - padR, ph = H - padT - padB;
  let yMin = 100, yMax = 45;
  lastLiveTrace.forEach(p => { yMin = Math.min(yMin, p.ths - 2); yMax = Math.max(yMax, p.tj + 2); });
  yMin = Math.floor(yMin / 2) * 2; yMax = Math.ceil(yMax / 2) * 2;
  const xOf = t => padL + (t / 20.0) * pw;
  const yOf = v => padT + ph - ((v - yMin) / Math.max(1, yMax - yMin)) * ph;

  ctx.strokeStyle = "#263449"; ctx.lineWidth = 1;
  for (let k = 0; k <= 4; k++) {
    const yy = padT + (k / 4) * ph;
    ctx.beginPath(); ctx.moveTo(padL, yy); ctx.lineTo(W - padR, yy); ctx.stroke();
    ctx.fillStyle = "#94a3b8"; ctx.font = "10px sans-serif";
    ctx.fillText((yMax - (k / 4) * (yMax - yMin)).toFixed(1) + "°C", 6, yy + 3);
  }
  if (41.0 >= yMin && 41.0 <= yMax) {
    ctx.strokeStyle = "#ef4444"; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(padL, yOf(41.0)); ctx.lineTo(W - padR, yOf(41.0)); ctx.stroke();
    ctx.setLineDash([]); ctx.fillStyle = "#fca5a5"; ctx.fillText("41.0°C Research Cap", padL + 8, yOf(41.0) - 5);
  }
  const plotLine = (key, col) => {
    ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath();
    lastLiveTrace.forEach((p, idx) => { const x = xOf(p.t_min), y = yOf(p[key]); if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
    ctx.stroke();
  };
  plotLine("tj", "#f59e0b"); plotLine("ths", "#22c55e"); plotLine("tair", "#38bdf8");
  ctx.fillStyle = "#e2e8f0"; ctx.font = "10.5px sans-serif";
  ctx.fillText("Time (0 – 20 min)", padL + pw / 2 - 40, H - 6);
  ctx.fillStyle = "#f59e0b"; ctx.fillText("— T_j", W - 180, 14);
  ctx.fillStyle = "#22c55e"; ctx.fillText("— T_hs", W - 130, 14);
  ctx.fillStyle = "#38bdf8"; ctx.fillText("— T_air", W - 80, 14);
}

function populateDashboardTables() {
  const tbA = document.querySelector("#tbl_arch tbody");
  V3_DATA.arch_stress.forEach(r => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${r.architecture}</td><td>${r.max_channel_cv_pct.toFixed(2)}%</td><td>${r.max_t_hs_c.toFixed(2)}°C</td><td>${r.fluence_error_pct.toFixed(2)}%</td><td>${r.total_battery_energy_wh.toFixed(3)}</td><td>${r.termination_reason}</td>`;
    tbA.appendChild(tr);
  });
  const tbM = document.querySelector("#tbl_mc tbody");
  V3_DATA.mc_summary.forEach(r => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${r.domain}</td><td>${r.metric}</td><td>${r.unit}</td><td>${r.mean.toFixed(3)} ± ${r.std.toFixed(3)}</td><td>[${r.p5_0.toFixed(3)}, ${r.p95_0.toFixed(3)}]</td>`;
    tbM.appendChild(tr);
  });
}

function drawStaticDashboardCharts() {
  // 1) Solar monthly SoC
  const cvS = document.getElementById("cv_solar"), ctxS = cvS.getContext("2d");
  const W = cvS.width, H = cvS.height, padL = 44, padR = 16, padT = 18, padB = 26, pw = W - padL - padR, ph = H - padT - padB;
  ctxS.strokeStyle = "#263449"; ctxS.lineWidth = 1;
  [20, 40, 60, 80, 100].forEach(v => {
    const y = padT + ph - ((v - 15) / 88) * ph;
    ctxS.beginPath(); ctxS.moveTo(padL, y); ctxS.lineTo(W - padR, y); ctxS.stroke();
    ctxS.fillStyle = "#94a3b8"; ctxS.font = "10px sans-serif"; ctxS.fillText(v + "%", 8, y + 3);
  });
  const drawSLine = (arr, col) => {
    ctxS.strokeStyle = col; ctxS.lineWidth = 2; ctxS.beginPath();
    arr.forEach((r, i) => {
      const x = padL + (i / 11) * pw, y = padT + ph - ((r.mean_soc - 15) / 88) * ph;
      if (i === 0) ctxS.moveTo(x, y); else ctxS.lineTo(x, y);
    });
    ctxS.stroke();
  };
  drawSLine(V3_DATA.solar_monthly_fixed, "#ef4444");
  drawSLine(V3_DATA.solar_monthly_adaptive, "#22c55e");
  ctxS.fillStyle = "#ef4444"; ctxS.fillText("— Fixed Schedule Mean SoC", 55, 14);
  ctxS.fillStyle = "#22c55e"; ctxS.fillText("— Adaptive Scheduler Mean SoC", 230, 14);
  ctxS.fillStyle = "#94a3b8"; ctxS.fillText("Month (Jan – Dec 2024 Hyderabad NASA POWER)", W / 2 - 110, H - 6);

  // 2) Pareto
  const cvP = document.getElementById("cv_pareto"), ctxP = cvP.getContext("2d");
  const pw2 = cvP.width - 52, ph2 = cvP.height - 44;
  ctxP.strokeStyle = "#38bdf8"; ctxP.lineWidth = 2; ctxP.beginPath();
  V3_DATA.pareto.forEach((p, idx) => {
    const x = 38 + (p.max_channel_cv_pct / 16.0) * pw2;
    const y = 16 + ph2 - (p.m1_energy_4j_wh / 1.05) * ph2;
    if (idx === 0) ctxP.moveTo(x, y); else ctxP.lineTo(x, y);
  });
  ctxP.stroke();
  ctxP.fillStyle = "#e2e8f0"; ctxP.font = "10px sans-serif";
  ctxP.fillText("Wavelength-Fair Pareto (CV vs Wh)", 38, 13);
  ctxP.fillText("Worst Ch CV (%)", 100, cvP.height - 6);

  // 3) MC Histogram
  const cvM = document.getElementById("cv_mc"), ctxM = cvM.getContext("2d");
  const bins = new Array(20).fill(0);
  V3_DATA.mc_irradiance_samples.forEach(v => {
    const idx = Math.max(0, Math.min(19, Math.floor((v - 3.6) / (4.2 / 20))));
    bins[idx]++;
  });
  const bmax = Math.max(...bins, 1);
  bins.forEach((c, i) => {
    const bh = (c / bmax) * (cvM.height - 46);
    ctxM.fillStyle = "#38bdf8";
    ctxM.fillRect(26 + i * ((cvM.width - 36) / 20), cvM.height - 26 - bh, ((cvM.width - 36) / 20) - 2, bh);
  });
  ctxM.fillStyle = "#e2e8f0"; ctxM.font = "10px sans-serif";
  ctxM.fillText("MC Irradiance Spread (3.6–7.8 mW/cm²)", 26, 13);
  ctxM.fillText("Mode 1 Irradiance (mW/cm²)", 75, cvM.height - 6);
}

function exportSimulationCSV() {
  const header = "time_min,t_j_c,t_hs_c,t_air_c\n";
  const body = lastLiveTrace.map(r => `${r.t_min.toFixed(2)},${r.tj.toFixed(3)},${r.ths.toFixed(3)},${r.tair.toFixed(3)}`).join("\n");
  const blob = new Blob([header + body], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "lumovita_v3_virtual_lab_trace.csv";
  a.click();
}

populateDashboardTables();
drawStaticDashboardCharts();
updateAll();
</script>
</body>
</html>
"""


def main() -> None:
    payload = build_embedded_payload()
    out_path = V3_ROOT / "virtual_lab" / "lumovita_virtual_lab.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_out = HTML_TEMPLATE.replace("__EMBEDDED_JSON__", json.dumps(payload))
    out_path.write_text(html_out, encoding="utf-8")
    print(f"Built LUMOVITA V3.0 Virtual Research Lab -> {out_path} ({len(html_out):,} bytes)")


if __name__ == "__main__":
    main()
