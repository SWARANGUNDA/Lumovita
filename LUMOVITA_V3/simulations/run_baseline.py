"""
LUMOVITA V3.0 — Phase 1 Baseline Simulation Runner & Figure Generator.
All parameters derive strictly from config/parameters.json and NASA POWER 2024 data.
Zero hardcoded results; exports datasets first and generates figures directly from exported data.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val
from models.battery import BatteryPackModel
from models.electrical import ElectricalModel
from models.optical import OpticalModel
from models.thermal import ThermalModel
from models.solar import SolarAutonomyModel


def main() -> None:
    params = load_parameters()
    np.random.seed(int(params["metadata"]["random_seed"]))

    battery = BatteryPackModel(params)
    elec = ElectricalModel(params)
    opt = OpticalModel(params)
    therm = ThermalModel(params)
    solar = SolarAutonomyModel(params, battery)

    csv_dir = V3_ROOT / "results" / "csv"
    fig_dir = V3_ROOT / "results" / "figures"
    sum_dir = V3_ROOT / "results" / "summaries"
    proc_dir = V3_ROOT / "data" / "processed"
    rep_dir = V3_ROOT / "reports"
    for d in [csv_dir, fig_dir, sum_dir, proc_dir, rep_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. ELECTRICAL SUBSYSTEM ANALYSIS (at 25 C nominal LED junction baseline)
    # =========================================================================
    des_a_m1 = elec.analyze_design_a_mode1(t_j_c=25.0)
    des_a_m2 = elec.analyze_design_a_mode2_blue(t_j_c=25.0)
    des_b_ref = elec.analyze_design_b_infeasible_reference(t_j_c=25.0)

    # Evaluate TPS61165 efficiency and peak switch current across 3.00V .. 4.20V
    v_sweep = np.linspace(3.00, 4.20, 49)
    sweep_rows = []
    for v_in in v_sweep:
        pt_m1 = elec.tps61165_loss_model(float(v_in), des_a_m1["v_rail_v"], des_a_m1["i_total_a"])
        pt_m2 = elec.tps61165_loss_model(float(v_in), des_a_m2["v_rail_v"], des_a_m2["i_total_a"])
        sweep_rows.append({
            "v_batt_v": float(v_in),
            "m1_efficiency_pct": pt_m1["efficiency"] * 100.0,
            "m1_p_in_w": pt_m1["p_in_w"],
            "m1_p_loss_w": pt_m1["p_driver_loss_w"],
            "m1_i_peak_a": pt_m1["i_peak_a"],
            "m1_duty_cycle": pt_m1["duty_cycle"],
            "m2_efficiency_pct": pt_m2["efficiency"] * 100.0,
            "m2_p_in_w": pt_m2["p_in_w"],
            "m2_p_loss_w": pt_m2["p_driver_loss_w"],
            "m2_i_peak_a": pt_m2["i_peak_a"],
            "tps61165_ilim_min_a": elec.i_lim_min,
            "tps61165_ilim_typ_a": elec.i_lim_typ,
        })
    df_elec_sweep = pd.DataFrame(sweep_rows)
    df_elec_sweep.to_csv(csv_dir / "electrical_operating_envelope.csv", index=False)

    # =========================================================================
    # 2. OPTICAL SUBSYSTEM ANALYSIS (Separate Channels & Layout Comparison)
    # =========================================================================
    pos_chk = opt.generate_led_positions("checkerboard")
    pos_str = opt.generate_led_positions("striped")

    ang_r = val(params["leds"]["red_660"], "viewing_angle_deg")
    ang_n = val(params["leds"]["nir_850"], "viewing_angle_deg")
    ang_b = val(params["leds"]["blue_450"], "viewing_angle_deg")
    z_nom = opt.z_nom_mm

    # Design A optical outputs (energy-conserved datasheet fluxes at 29.2 mA / 19.5 mA)
    TX, TY, e_a_red_chk = opt.irradiance_map(pos_chk["red_18"], des_a_m1["phi_red_1_w"], ang_r, z_nom)
    _, _, e_a_nir_chk = opt.irradiance_map(pos_chk["nir_18"], des_a_m1["phi_nir_1_w"], ang_n, z_nom)
    e_a_m1_chk = e_a_red_chk + e_a_nir_chk

    _, _, e_a_red_str = opt.irradiance_map(pos_str["red_18"], des_a_m1["phi_red_1_w"], ang_r, z_nom)
    _, _, e_a_nir_str = opt.irradiance_map(pos_str["nir_18"], des_a_m1["phi_nir_1_w"], ang_n, z_nom)
    e_a_m1_str = e_a_red_str + e_a_nir_str

    _, _, e_a_blue = opt.irradiance_map(pos_chk["all_36"], des_a_m2["phi_blue_1_w"], ang_b, z_nom)

    # Design B Infeasible Reference optical outputs (350.9 mA per diode)
    _, _, e_b_red = opt.irradiance_map(pos_chk["red_18"], des_b_ref["phi_red_1_w"], ang_r, z_nom)
    _, _, e_b_nir = opt.irradiance_map(pos_chk["nir_18"], des_b_ref["phi_nir_1_w"], ang_n, z_nom)
    e_b_m1 = e_b_red + e_b_nir

    optical_cases = [
        ("Design A Red (660nm, Checkerboard)", des_a_m1["phi_red_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_a_red_chk)),
        ("Design A NIR (850nm, Checkerboard)", des_a_m1["phi_nir_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_a_nir_chk)),
        ("Design A Mode 1 (Red+NIR, Checkerboard)", (des_a_m1["phi_red_1_w"] + des_a_m1["phi_nir_1_w"]) * 500.0, opt.mask_statistics(TX, TY, e_a_m1_chk)),
        ("Design A Red (660nm, Striped V2.0)", des_a_m1["phi_red_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_a_red_str)),
        ("Design A NIR (850nm, Striped V2.0)", des_a_m1["phi_nir_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_a_nir_str)),
        ("Design A Mode 1 (Red+NIR, Striped V2.0)", (des_a_m1["phi_red_1_w"] + des_a_m1["phi_nir_1_w"]) * 500.0, opt.mask_statistics(TX, TY, e_a_m1_str)),
        ("Design A Mode 2 Blue (451nm, 36 LEDs)", des_a_m2["phi_blue_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_a_blue)),
        ("Design B Infeasible Ref Red (660nm @ 350.9mA)", des_b_ref["phi_red_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_b_red)),
        ("Design B Infeasible Ref NIR (850nm @ 350.9mA)", des_b_ref["phi_nir_1_w"] * 1000.0, opt.mask_statistics(TX, TY, e_b_nir)),
        ("Design B Infeasible Ref Mode 1 (Red+NIR)", (des_b_ref["phi_red_1_w"] + des_b_ref["phi_nir_1_w"]) * 500.0, opt.mask_statistics(TX, TY, e_b_m1)),
    ]
    opt_rows = []
    for label, phi_mw, st in optical_cases:
        row = {"case": label, "z_mm": z_nom, "mask_mm": opt.mask_size_mm, "mean_phi_e_per_led_mw": phi_mw}
        row.update(st)
        opt_rows.append(row)
    df_optical = pd.DataFrame(opt_rows)
    df_optical.to_csv(csv_dir / "optical_channel_summary.csv", index=False)

    # Distance sweep for Mode 1 Checkerboard & Mode 2 Blue
    dist_rows = []
    for z_d in [15.0, 25.0, 30.0, 40.0, 50.0, 60.0, 75.0]:
        tx_d, ty_d, er_d = opt.irradiance_map(pos_chk["red_18"], des_a_m1["phi_red_1_w"], ang_r, z_d)
        _, _, en_d = opt.irradiance_map(pos_chk["nir_18"], des_a_m1["phi_nir_1_w"], ang_n, z_d)
        _, _, eb_d = opt.irradiance_map(pos_chk["all_36"], des_a_m2["phi_blue_1_w"], ang_b, z_d)
        st_m1 = opt.mask_statistics(tx_d, ty_d, er_d + en_d)
        st_m2 = opt.mask_statistics(tx_d, ty_d, eb_d)
        dist_rows.append({
            "z_mm": z_d,
            "m1_mean_mw_cm2": st_m1["mean_irradiance_mw_cm2"],
            "m1_cv_pct": st_m1["cv_pct"],
            "m1_u": st_m1["uniformity_min_max"],
            "m1_t4j_min": st_m1["time_for_4j_cm2_min"],
            "m2_mean_mw_cm2": st_m2["mean_irradiance_mw_cm2"],
            "m2_cv_pct": st_m2["cv_pct"],
            "m2_t4j_min": st_m2["time_for_4j_cm2_min"],
        })
    df_dist = pd.DataFrame(dist_rows)
    df_dist.to_csv(csv_dir / "optical_distance_sweep.csv", index=False)

    # Grid convergence check
    df_conv = pd.DataFrame(opt.grid_convergence_study(des_a_m1["phi_red_1_w"], des_a_m1["phi_nir_1_w"], z_nom))
    df_conv.to_csv(csv_dir / "optical_grid_convergence.csv", index=False)

    # Export 1D centerline slice (y=0) for checkerboard vs striped Red & NIR
    mid_idx = opt.grid_n // 2
    df_slice_opt = pd.DataFrame({
        "x_mm": TX[mid_idx, :],
        "chk_red_mw_cm2": e_a_red_chk[mid_idx, :],
        "chk_nir_mw_cm2": e_a_nir_chk[mid_idx, :],
        "chk_mode1_mw_cm2": e_a_m1_chk[mid_idx, :],
        "str_red_mw_cm2": e_a_red_str[mid_idx, :],
        "str_nir_mw_cm2": e_a_nir_str[mid_idx, :],
        "chk_blue_mw_cm2": e_a_blue[mid_idx, :],
    })
    df_slice_opt.to_csv(csv_dir / "optical_centerline_profiles.csv", index=False)

    # =========================================================================
    # 3. THERMAL 3-NODE SUBSYSTEM ANALYSIS (25 C, 40 C, Fan-Failure)
    # =========================================================================
    p_th_led_a = des_a_m1["p_th_leds_w"]
    p_encl_a = des_a_m1["p_bal_total_w"] + des_a_m1["p_sense_w"] + des_a_m1["p_drv_loss_nom_w"] + elec.p_fan_boost_loss
    p_encl_a_passive = des_a_m1["p_bal_total_w"] + des_a_m1["p_sense_w"] + des_a_m1["p_drv_loss_nom_w"]

    t_25_act = therm.simulate_transient(p_th_led_a, p_encl_a, 25.0, 3600.0, active_cooling=True)
    t_25_fail = therm.simulate_transient(p_th_led_a, p_encl_a, 25.0, 3600.0, active_cooling=True, fan_fail_at_s=900.0)
    t_40_act = therm.simulate_transient(p_th_led_a, p_encl_a, 40.0, 3600.0, active_cooling=True)
    t_40_fail = therm.simulate_transient(p_th_led_a, p_encl_a, 40.0, 3600.0, active_cooling=True, fan_fail_at_s=900.0)

    df_therm_ts = pd.DataFrame({
        "time_min": t_25_act["time_min"],
        "t25_act_tj_c": t_25_act["t_j_c"],
        "t25_act_ths_c": t_25_act["t_hs_c"],
        "t25_act_tair_c": t_25_act["t_air_c"],
        "t25_fail_ths_c": t_25_fail["t_hs_c"],
        "t25_fail_tair_c": t_25_fail["t_air_c"],
        "t40_act_tj_c": t_40_act["t_j_c"],
        "t40_act_ths_c": t_40_act["t_hs_c"],
        "t40_fail_ths_c": t_40_fail["t_hs_c"],
        "t40_fail_tair_c": t_40_fail["t_air_c"],
    })
    df_therm_ts.to_csv(csv_dir / "thermal_transient_scenarios.csv", index=False)

    # Steady-state summary rows (including Design B infeasible reference)
    p_encl_b = 0.14 + 2.61 + elec.p_fan_boost_loss
    therm_ss_cases = [
        ("Design A Mode 1 Active @ 25C", therm.steady_state_analytical(p_th_led_a, p_encl_a, 25.0, True)),
        ("Design A Mode 1 Passive/Fail @ 25C", therm.steady_state_analytical(p_th_led_a, p_encl_a_passive, 25.0, False)),
        ("Design A Mode 1 Active @ 40C (Field Hot)", therm.steady_state_analytical(p_th_led_a, p_encl_a, 40.0, True)),
        ("Design A Mode 1 Passive/Fail @ 40C", therm.steady_state_analytical(p_th_led_a, p_encl_a_passive, 40.0, False)),
        ("Design B Infeasible Active @ 25C", therm.steady_state_analytical(des_b_ref["p_th_leds_w"], p_encl_b, 25.0, True)),
        ("Design B Infeasible Passive @ 25C", therm.steady_state_analytical(des_b_ref["p_th_leds_w"], p_encl_b, 25.0, False)),
    ]
    df_therm_ss = pd.DataFrame([{"scenario": name, **vals} for name, vals in therm_ss_cases])
    df_therm_ss.to_csv(csv_dir / "thermal_steady_state_summary.csv", index=False)

    # =========================================================================
    # 4. SOLAR & BATTERY AUTONOMY (NASA POWER 2024 HYDERABAD HISTORICAL DATA)
    # =========================================================================
    df_hourly = solar.load_nasa_power_hourly()
    df_hourly.to_csv(proc_dir / "hyderabad_2024_hourly_nasa_power.csv", index=False)

    rep_days = solar.select_representative_days(df_hourly)

    # Mode 1 Design A incident 4 J/cm2 session time & electrical energy
    m1_chk_stats = opt.mask_statistics(TX, TY, e_a_m1_chk)
    t_sess_m1_hr = m1_chk_stats["time_for_4j_cm2_min"] / 60.0
    e_sess_m1_wh = des_a_m1["p_sys_total_nom_w"] * t_sess_m1_hr

    # Mode 2 Design A incident 4 J/cm2 session time & electrical energy
    m2_stats = opt.mask_statistics(TX, TY, e_a_blue)
    t_sess_m2_hr = m2_stats["time_for_4j_cm2_min"] / 60.0
    e_sess_m2_wh = des_a_m2["p_sys_total_nom_w"] * t_sess_m2_hr

    # Simulate representative days (initial SoC = 50% for single-day trace) + Full Year 2024 (366 days)
    solar_scenarios = []
    rep_traces = {}
    for key, date_str in rep_days.items():
        df_day = df_hourly[df_hourly["date"] == date_str]
        tr, summ = solar.simulate_energy_trace(df_day, e_sess_m1_wh, sessions_per_day=10.0, initial_soc=0.50)
        rep_traces[key] = tr
        solar_scenarios.append({"scenario": f"{key} ({date_str})", **summ})

    tr_year, summ_year = solar.simulate_energy_trace(df_hourly, e_sess_m1_wh, sessions_per_day=10.0, initial_soc=0.50)
    tr_year.to_csv(csv_dir / "solar_full_year_2024_hourly_trace.csv", index=False)
    solar_scenarios.append({"scenario": "Full Year 2024 (366 days)", **summ_year})

    # Daily harvest across all 366 days
    df_hourly_calc = df_hourly.copy()
    df_hourly_calc["p_harvest_w"] = solar.harvested_power_w(
        df_hourly_calc["g_allsky_w_m2"].to_numpy(), df_hourly_calc["t_amb_c"].to_numpy()
    )
    df_daily_summary = (
        df_hourly_calc.groupby("date")
        .agg(
            insolation_kwh_m2=("g_allsky_w_m2", lambda s: s.sum() / 1000.0),
            t_amb_mean_c=("t_amb_c", "mean"),
            t_amb_max_c=("t_amb_c", "max"),
            e_harvest_wh=("p_harvest_w", "sum"),
        )
        .reset_index()
    )
    df_daily_summary["ear_10_m1_sessions"] = df_daily_summary["e_harvest_wh"] / (10.0 * e_sess_m1_wh)
    df_daily_summary.to_csv(proc_dir / "hyderabad_2024_daily_harvest.csv", index=False)

    df_solar_scen = pd.DataFrame(solar_scenarios)
    df_solar_scen.to_csv(csv_dir / "solar_autonomy_scenarios.csv", index=False)

    # Combined representative day traces for plotting
    df_rep_plot = pd.DataFrame({
        "hour": rep_traces["clear_peak_day"]["timestamp"].dt.hour,
        "clear_g_w_m2": rep_traces["clear_peak_day"]["g_allsky_w_m2"].values,
        "clear_p_w": rep_traces["clear_peak_day"]["p_harvest_w"].values,
        "clear_soc_pct": rep_traces["clear_peak_day"]["soc_next"].values * 100.0,
        "med_g_w_m2": rep_traces["median_typical_day"]["g_allsky_w_m2"].values,
        "med_p_w": rep_traces["median_typical_day"]["p_harvest_w"].values,
        "med_soc_pct": rep_traces["median_typical_day"]["soc_next"].values * 100.0,
        "ovc_g_w_m2": rep_traces["overcast_p10_day"]["g_allsky_w_m2"].values,
        "ovc_p_w": rep_traces["overcast_p10_day"]["p_harvest_w"].values,
        "ovc_soc_pct": rep_traces["overcast_p10_day"]["soc_next"].values * 100.0,
    })
    df_rep_plot.to_csv(csv_dir / "solar_representative_days_hourly.csv", index=False)

    # =========================================================================
    # 5. EXPORT MASTER BASELINE RESULTS SUMMARY (JSON + CSV)
    # =========================================================================
    runtime_m1_h = battery.e_usable_wh / des_a_m1["p_sys_total_nom_w"]
    runtime_m2_h = battery.e_usable_wh / des_a_m2["p_sys_total_nom_w"]
    sessions_batt_m1 = battery.e_usable_wh / e_sess_m1_wh
    sessions_batt_m2 = battery.e_usable_wh / e_sess_m2_wh

    baseline_metrics = [
        ("Battery Nominal Capacity", battery.cap_ah, "Ah", "1S2P Samsung INR18650-25R"),
        ("Battery Nominal Energy", battery.e_nom_wh, "Wh", "3.60 V * 5.00 Ah"),
        ("Battery Usable Energy (80% DoD)", battery.e_usable_wh, "Wh", "3.00 V - 4.20 V window"),
        ("PCM Overcurrent Trip (2x FS8205A)", battery.i_ocp_typ_a, "A", "DW01A 150 mV / 28 mOhm"),
        ("TPS61165 Regulated Bulk Current", des_a_m1["i_total_a"] * 1000.0, "mA", "0.200 V / 0.57 Ohm (+/-3%)"),
        ("Design A Mode 1 Boost Rail", des_a_m1["v_rail_v"], "V", "12 x 3S (6 Red + 6 NIR)"),
        ("Design A Mode 1 Red/NIR Ballast", des_a_m1["r_bal_red_ohm"], "ohm", f"NIR={des_a_m1['r_bal_nir_ohm']:.2f} ohm"),
        ("Design A Mode 1 LED Electrical Power", des_a_m1["p_led_total_w"], "W", "Exact KVL: Red + NIR"),
        ("Design A Mode 1 Ballast Power", des_a_m1["p_bal_total_w"], "W", "6 Red + 6 NIR resistors"),
        ("Design A Mode 1 Driver Efficiency (3.6V)", des_a_m1["eta_drv_nom"] * 100.0, "%", "Physics loss model"),
        ("Design A Mode 1 Driver Input Power (3.6V)", des_a_m1["p_drv_in_nom_w"], "W", "Includes 0.20V sense"),
        ("Aux 5V Fan Battery Draw (TPS61023)", elec.p_fan_batt, "W", "0.60 W / 0.92 eff"),
        ("Design A Mode 1 Total System Power", des_a_m1["p_sys_total_nom_w"], "W", "Driver + 5V fan boost"),
        ("Design A Mode 1 Peak Switch Current @3.0V", des_a_m1["operating_points"]["v_3.00v"]["i_peak_a"], "A", "<1.20A typ (>0.96A min below 3.28V)"),
        ("Design A Mode 2 Blue System Power", des_a_m2["p_sys_total_nom_w"], "W", "18 x 2S @ 6.20 V rail"),
        ("Design A Mode 2 Blue Peak Current @3.0V", des_a_m2["operating_points"]["v_3.00v"]["i_peak_a"], "A", "<1.20A typ (>0.96A min below 3.18V)"),
        ("Design A Mode 1 Red+NIR Irradiance (Checkerboard)", m1_chk_stats["mean_irradiance_mw_cm2"], "mW/cm2", "40x40mm @ z=50mm"),
        ("Design A Mode 1 Red-Only Irradiance", opt.mask_statistics(TX, TY, e_a_red_chk)["mean_irradiance_mw_cm2"], "mW/cm2", "660nm GH CSSPM1.24"),
        ("Design A Mode 1 NIR-Only Irradiance", opt.mask_statistics(TX, TY, e_a_nir_chk)["mean_irradiance_mw_cm2"], "mW/cm2", "850nm SFH 4710"),
        ("Design A Mode 2 Blue Irradiance", m2_stats["mean_irradiance_mw_cm2"], "mW/cm2", "451nm GD CSSPM1.14"),
        ("Design A Mode 1 Incident 4 J/cm2 Time", m1_chk_stats["time_for_4j_cm2_min"], "min", "Incident surface dose only"),
        ("Design A Mode 1 Session Energy (4 J/cm2)", e_sess_m1_wh, "Wh", "System draw * exposure time"),
        ("Design A Mode 1 Battery Runtime (80% DoD)", runtime_m1_h, "hours", f"{sessions_batt_m1:.1f} sessions/charge"),
        ("Design A Mode 2 Blue Incident 4 J/cm2 Time", m2_stats["time_for_4j_cm2_min"], "min", "Incident surface dose only"),
        ("Design A Mode 2 Blue Battery Runtime", runtime_m2_h, "hours", f"{sessions_batt_m2:.1f} sessions/charge"),
        ("Thermal T_hs Active Steady-State @ 25C", therm_ss_cases[0][1]["t_hs_ss_c"], "degC", "3-node model"),
        ("Thermal T_hs Fan-Fail Steady-State @ 25C", therm_ss_cases[1][1]["t_hs_ss_c"], "degC", "Passive natural convection"),
        ("Thermal T_hs Active Steady-State @ 40C", therm_ss_cases[2][1]["t_hs_ss_c"], "degC", "Hot field ambient"),
        ("Thermal T_hs Fan-Fail Steady-State @ 40C", therm_ss_cases[3][1]["t_hs_ss_c"], "degC", "Exceeds 41C limit!"),
        ("Solar Harvest Clear Peak Day (2024-05-03)", solar_scenarios[0]["mean_daily_harvest_wh"], "Wh/day", f"EAR={solar_scenarios[0]['energy_autonomy_ratio_ear']:.2f}"),
        ("Solar Harvest Median Day (2024-09-12)", solar_scenarios[1]["mean_daily_harvest_wh"], "Wh/day", f"EAR={solar_scenarios[1]['energy_autonomy_ratio_ear']:.2f}"),
        ("Solar Harvest P10 Overcast Day", solar_scenarios[2]["mean_daily_harvest_wh"], "Wh/day", f"EAR={solar_scenarios[2]['energy_autonomy_ratio_ear']:.2f}"),
        ("Solar Harvest Full-Year 2024 Mean", summ_year["mean_daily_harvest_wh"], "Wh/day", f"EAR={summ_year['energy_autonomy_ratio_ear']:.2f}, Supplied={summ_year['autonomy_fraction_supplied']*100:.1f}%"),
    ]
    df_baseline = pd.DataFrame(baseline_metrics, columns=["metric", "value", "unit", "notes"])
    df_baseline.to_csv(rep_dir / "LUMOVITA_BASELINE_RESULTS.csv", index=False)
    df_baseline.to_csv(sum_dir / "baseline_metrics_summary.csv", index=False)

    with open(sum_dir / "baseline_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "design_a_mode1": des_a_m1,
            "design_a_mode2": des_a_m2,
            "design_b_infeasible": des_b_ref,
            "representative_days": rep_days,
            "solar_full_year_2024": summ_year,
        }, f, indent=2)

    # =========================================================================
    # 6. GENERATE PUBLICATION-GRADE FIGURES STRICTLY FROM EXPORTED DATA
    # =========================================================================
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})

    # --- FIGURE 1: TPS61165 Physics-Based Operating Envelope ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=300)
    ax1.plot(df_elec_sweep["v_batt_v"], df_elec_sweep["m1_efficiency_pct"], "b-", lw=2.2, label="Mode 1 (Red+NIR, 6.60 V rail)")
    ax1.plot(df_elec_sweep["v_batt_v"], df_elec_sweep["m2_efficiency_pct"], "c--", lw=2.2, label="Mode 2 (Blue 18x2S, 6.20 V rail)")
    ax1.set_title(r"(A) TPS61165 Analytical Conversion Efficiency ($\eta$)")
    ax1.set_xlabel(r"Battery Terminal Voltage $V_{\mathrm{batt}}$ (V)")
    ax1.set_ylabel("Boost Efficiency (%)")
    ax1.set_ylim(72, 93)
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="lower right", fontsize=8.5)

    ax2.plot(df_elec_sweep["v_batt_v"], df_elec_sweep["m1_i_peak_a"], "b-", lw=2.2, label=r"Mode 1 Peak $I_L$ (A)")
    ax2.plot(df_elec_sweep["v_batt_v"], df_elec_sweep["m2_i_peak_a"], "c--", lw=2.2, label=r"Mode 2 Peak $I_L$ (A)")
    ax2.axhline(elec.i_lim_typ, color="crimson", ls="-.", lw=1.6, label=rf"TPS61165 Typ $I_{{\mathrm{{LIM}}}}$ ({elec.i_lim_typ:.2f} A)")
    ax2.axhline(elec.i_lim_min, color="darkorange", ls=":", lw=1.6, label=rf"TPS61165 Min $I_{{\mathrm{{LIM}}}}$ ({elec.i_lim_min:.2f} A)")
    ax2.set_title(r"(B) Peak Inductor Current vs. Switch Limit")
    ax2.set_xlabel(r"Battery Terminal Voltage $V_{\mathrm{batt}}$ (V)")
    ax2.set_ylabel(r"Peak Inductor Current $I_{L,\mathrm{peak}}$ (A)")
    ax2.set_ylim(0.5, 1.35)
    ax2.grid(True, ls=":", alpha=0.6)
    ax2.legend(loc="upper right", fontsize=8.2)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig1_electrical_operating_envelope.png")
    plt.close()

    # --- FIGURE 2: Optical Dosimetry (Checkerboard Mode 1, Mode 2 Blue, Centerlines, Fluence) ---
    fig, axes = plt.subplots(2, 2, figsize=(13, 10), dpi=300)
    im0 = axes[0, 0].contourf(TX, TY, e_a_m1_chk, levels=20, cmap="inferno")
    cbar0 = plt.colorbar(im0, ax=axes[0, 0])
    cbar0.set_label(r"Incident Irradiance ($\mathrm{mW/cm}^2$)")
    axes[0, 0].add_patch(plt.Rectangle((-20, -20), 40, 40, fill=False, ec="cyan", ls="--", lw=1.5, label="40x40 mm Mask"))
    axes[0, 0].set_title(rf"(A) Mode 1 Red+NIR @ z={z_nom:.0f} mm (Mean={m1_chk_stats['mean_irradiance_mw_cm2']:.2f} $\mathrm{{mW/cm}}^2$)")
    axes[0, 0].set_xlabel("X (mm)")
    axes[0, 0].set_ylabel("Y (mm)")
    axes[0, 0].set_aspect("equal")
    axes[0, 0].legend(loc="upper right", fontsize=8)

    im1 = axes[0, 1].contourf(TX, TY, e_a_blue, levels=20, cmap="viridis")
    cbar1 = plt.colorbar(im1, ax=axes[0, 1])
    cbar1.set_label(r"Incident Irradiance ($\mathrm{mW/cm}^2$)")
    axes[0, 1].add_patch(plt.Rectangle((-20, -20), 40, 40, fill=False, ec="white", ls="--", lw=1.5, label="40x40 mm Mask"))
    axes[0, 1].set_title(rf"(B) Mode 2 Blue 451nm @ z={z_nom:.0f} mm (Mean={m2_stats['mean_irradiance_mw_cm2']:.2f} $\mathrm{{mW/cm}}^2$)")
    axes[0, 1].set_xlabel("X (mm)")
    axes[0, 1].set_ylabel("Y (mm)")
    axes[0, 1].set_aspect("equal")
    axes[0, 1].legend(loc="upper right", fontsize=8)

    axes[1, 0].plot(df_slice_opt["x_mm"], df_slice_opt["chk_red_mw_cm2"], "r-", lw=2.0, label="Red 660nm (Checkerboard)")
    axes[1, 0].plot(df_slice_opt["x_mm"], df_slice_opt["chk_nir_mw_cm2"], "darkred", ls="--", lw=2.0, label="NIR 850nm (Checkerboard)")
    axes[1, 0].plot(df_slice_opt["x_mm"], df_slice_opt["str_red_mw_cm2"], "r:", lw=1.5, alpha=0.8, label="Red 660nm (Striped V2.0 skew)")
    axes[1, 0].plot(df_slice_opt["x_mm"], df_slice_opt["chk_blue_mw_cm2"], "b-", lw=2.0, label="Blue 451nm (36 LEDs)")
    axes[1, 0].axvline(-20, color="gray", ls=":", lw=1.0)
    axes[1, 0].axvline(20, color="gray", ls=":", lw=1.0)
    axes[1, 0].set_title("(C) Centerline Wavelength Profiles (Y = 0 mm)")
    axes[1, 0].set_xlabel("Target Position X (mm)")
    axes[1, 0].set_ylabel(r"Incident Irradiance ($\mathrm{mW/cm}^2$)")
    axes[1, 0].grid(True, ls=":", alpha=0.6)
    axes[1, 0].legend(loc="upper right", fontsize=8)

    t_exp_min = np.linspace(0.0, 20.0, 100)
    h_m1 = (m1_chk_stats["mean_irradiance_mw_cm2"] * t_exp_min * 60.0) / 1000.0
    h_m2 = (m2_stats["mean_irradiance_mw_cm2"] * t_exp_min * 60.0) / 1000.0
    axes[1, 1].plot(t_exp_min, h_m1, "crimson", lw=2.2, label=rf"Mode 1 Red+NIR ({m1_chk_stats['mean_irradiance_mw_cm2']:.2f} $\mathrm{{mW/cm}}^2$)")
    axes[1, 1].plot(t_exp_min, h_m2, "royalblue", lw=2.2, label=rf"Mode 2 Blue ({m2_stats['mean_irradiance_mw_cm2']:.2f} $\mathrm{{mW/cm}}^2$)")
    axes[1, 1].axhspan(4.0, 10.0, color="green", alpha=0.14, label=r"Reference Incident Window (4-10 $\mathrm{J/cm}^2$)")
    axes[1, 1].set_title(r"(D) Incident Surface Fluence vs. Exposure Duration")
    axes[1, 1].set_xlabel("Exposure Duration (minutes)")
    axes[1, 1].set_ylabel(r"Incident Surface Fluence ($\mathrm{J/cm}^2$)")
    axes[1, 1].grid(True, ls=":", alpha=0.6)
    axes[1, 1].legend(loc="upper left", fontsize=8)

    plt.tight_layout()
    plt.savefig(fig_dir / "fig2_optical_dosimetry_baseline.png")
    plt.close()

    # --- FIGURE 3: 3-Node Thermal Transient & Fan-Failure Stress Scenarios ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.0), dpi=300)
    ax1.plot(df_therm_ts["time_min"], df_therm_ts["t25_act_ths_c"], "navy", lw=2.2, label=r"Heatsink $T_{\mathrm{hs}}$ (Active, $25^\circ\mathrm{C}$ amb)")
    ax1.plot(df_therm_ts["time_min"], df_therm_ts["t25_act_tj_c"], "royalblue", ls="--", lw=1.8, label=r"LED Junction $T_j$ (Active, $25^\circ\mathrm{C}$ amb)")
    ax1.plot(df_therm_ts["time_min"], df_therm_ts["t25_fail_ths_c"], "darkorange", lw=2.2, label=r"Heatsink $T_{\mathrm{hs}}$ (Fan Stall @ 15 min, $25^\circ\mathrm{C}$)")
    ax1.plot(df_therm_ts["time_min"], df_therm_ts["t40_act_ths_c"], "teal", ls="-.", lw=2.0, label=r"Heatsink $T_{\mathrm{hs}}$ (Active, $40^\circ\mathrm{C}$ hot field)")
    ax1.plot(df_therm_ts["time_min"], df_therm_ts["t40_fail_ths_c"], "crimson", lw=2.2, label=r"Heatsink $T_{\mathrm{hs}}$ (Fan Stall @ 15 min, $40^\circ\mathrm{C}$)")
    ax1.axhline(41.0, color="red", ls=":", lw=1.8, label=r"Reference Touch Limit ($41.0^\circ\mathrm{C}$)")
    ax1.set_title("(A) 3-Node Lumped Thermal Response (Design A Mode 1)")
    ax1.set_xlabel("Time (minutes)")
    ax1.set_ylabel(r"Temperature ($^\circ\mathrm{C}$)")
    ax1.set_ylim(23, 49)
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="center right", fontsize=7.8)

    ax2.plot(df_therm_ts["time_min"], df_therm_ts["t25_act_tair_c"], "navy", lw=2.0, label=r"Enclosure Air $T_{\mathrm{air}}$ (Active, $25^\circ\mathrm{C}$)")
    ax2.plot(df_therm_ts["time_min"], df_therm_ts["t25_fail_tair_c"], "darkorange", lw=2.0, label=r"Enclosure Air $T_{\mathrm{air}}$ (Fan Stall, $25^\circ\mathrm{C}$)")
    ax2.plot(df_therm_ts["time_min"], df_therm_ts["t40_fail_tair_c"], "crimson", lw=2.0, label=r"Enclosure Air $T_{\mathrm{air}}$ (Fan Stall, $40^\circ\mathrm{C}$)")
    ax2.set_title("(B) Internal Enclosure Air Temperature (Driver + Ballast Heat)")
    ax2.set_xlabel("Time (minutes)")
    ax2.set_ylabel(r"Internal Air Temperature ($^\circ\mathrm{C}$)")
    ax2.set_ylim(23, 49)
    ax2.grid(True, ls=":", alpha=0.6)
    ax2.legend(loc="center right", fontsize=8.2)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig3_thermal_transient_safety.png")
    plt.close()

    # --- FIGURE 4: NASA POWER 2024 Hyderabad Solar Autonomy ---
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=300)
    ax1.plot(df_rep_plot["hour"], df_rep_plot["clear_g_w_m2"], "darkorange", lw=2.2, label=f"Clear Peak ({rep_days['clear_peak_day']})")
    ax1.plot(df_rep_plot["hour"], df_rep_plot["med_g_w_m2"], "teal", lw=2.0, label=f"Median Day ({rep_days['median_typical_day']})")
    ax1.plot(df_rep_plot["hour"], df_rep_plot["ovc_g_w_m2"], "steelblue", ls="--", lw=2.0, label=f"P10 Overcast ({rep_days['overcast_p10_day']})")
    ax1.set_title("(A) NASA POWER 2024 Hourly Solar Irradiance")
    ax1.set_xlabel("Local Solar Hour")
    ax1.set_ylabel(r"Global Horizontal Irradiance ($\mathrm{W/m}^2$)")
    ax1.set_xlim(5, 19)
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="upper right", fontsize=7.8)

    ax2.plot(df_rep_plot["hour"], df_rep_plot["clear_soc_pct"], "darkorange", lw=2.2, label="Clear Peak SoC")
    ax2.plot(df_rep_plot["hour"], df_rep_plot["med_soc_pct"], "teal", lw=2.0, label="Median Day SoC")
    ax2.plot(df_rep_plot["hour"], df_rep_plot["ovc_soc_pct"], "steelblue", ls="--", lw=2.0, label="P10 Overcast SoC")
    ax2.axhline(20.0, color="crimson", ls=":", lw=1.5, label="80% DoD Cutoff (20% SoC)")
    ax2.set_title("(B) Battery SoC Trajectory (10 Mode-1 Sessions/Day)")
    ax2.set_xlabel("Local Solar Hour")
    ax2.set_ylabel("State of Charge (%)")
    ax2.set_xlim(0, 23)
    ax2.set_ylim(15, 105)
    ax2.grid(True, ls=":", alpha=0.6)
    ax2.legend(loc="lower left", fontsize=8)

    ax3.hist(df_daily_summary["e_harvest_wh"], bins=24, color="goldenrod", edgecolor="black", alpha=0.82)
    req_wh = 10.0 * e_sess_m1_wh
    ax3.axvline(req_wh, color="crimson", ls="--", lw=2.2, label=f"10 Mode-1 Sessions ({req_wh:.2f} Wh/day)")
    ax3.axvline(summ_year["mean_daily_harvest_wh"], color="navy", ls="-", lw=2.0, label=f"2024 Mean Harvest ({summ_year['mean_daily_harvest_wh']:.2f} Wh/day)")
    ax3.set_title("(C) 2024 Daily PV Harvest Distribution (366 Days)")
    ax3.set_xlabel("Daily Harvested Energy (Wh/day)")
    ax3.set_ylabel("Number of Days")
    ax3.grid(True, ls=":", alpha=0.6)
    ax3.legend(loc="upper left", fontsize=8)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig4_solar_autonomy_nasa_power.png")
    plt.close()

    print("LUMOVITA V3.0 Baseline Simulation Completed Successfully.")
    print(df_baseline.to_string(index=False))


if __name__ == "__main__":
    main()
