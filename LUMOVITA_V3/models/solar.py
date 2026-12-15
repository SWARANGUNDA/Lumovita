"""NASA POWER historical solar harvesting and battery autonomy simulation for LUMOVITA V3.0."""

import json
from pathlib import Path
from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd

from .config_loader import val, V3_ROOT
from .battery import BatteryPackModel


class SolarAutonomyModel:
    """Historical NASA POWER solar irradiance harvesting and step-by-step battery energy balance."""

    def __init__(self, params: Dict[str, Any], battery: BatteryPackModel):
        self.params = params
        self.battery = battery
        self.sh = params["solar_harvester"]

        self.p_mp_stc = val(self.sh, "panel_p_mp_stc_w")
        self.noct_c = val(self.sh, "panel_noct_c")
        self.gamma_per_c = val(self.sh, "panel_gamma_per_c")
        self.eta_cn3791 = val(self.sh, "cn3791_efficiency")

    def load_nasa_power_hourly(self, json_path: Path = None) -> pd.DataFrame:
        """Load NASA POWER hourly 2024 Hyderabad JSON into a clean DataFrame."""
        if json_path is None:
            json_path = V3_ROOT / "data" / "raw" / "nasa_power_hyderabad_hourly_2024.json"
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        p = raw["properties"]["parameter"]
        sw_all = p["ALLSKY_SFC_SW_DWN"]
        sw_clr = p["CLRSKY_SFC_SW_DWN"]
        t2m = p["T2M"]

        rows = []
        for ts, g_all in sw_all.items():
            g_c = sw_clr[ts]
            temp = t2m[ts]
            if g_all < -900 or temp < -900:
                continue
            dt = pd.to_datetime(ts, format="%Y%m%d%H")
            rows.append({
                "timestamp": dt,
                "date": dt.strftime("%Y-%m-%d"),
                "hour": dt.hour,
                "g_allsky_w_m2": float(g_all),
                "g_clrsky_w_m2": float(max(0.0, g_c)),
                "t_amb_c": float(temp),
            })
        df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
        return df

    def pv_cell_temp_c(self, g_w_m2: np.ndarray, t_amb_c: np.ndarray) -> np.ndarray:
        """Standard NOCT cell temperature model: T_cell = T_amb + G * (NOCT - 20) / 800."""
        return t_amb_c + g_w_m2 * ((self.noct_c - 20.0) / 800.0)

    def harvested_power_w(self, g_w_m2: np.ndarray, t_amb_c: np.ndarray) -> np.ndarray:
        """
        Compute PV DC output entering the battery charger (after temperature derating and CN3791 efficiency).
        Includes 0.1 W MPPT wake threshold (~20 W/m^2 minimum irradiance).
        """
        t_cell = self.pv_cell_temp_c(g_w_m2, t_amb_c)
        temp_factor = 1.0 - self.gamma_per_c * (t_cell - 25.0)
        p_pv = self.p_mp_stc * (g_w_m2 / 1000.0) * temp_factor
        p_out = np.where(g_w_m2 >= 20.0, np.clip(p_pv * self.eta_cn3791, 0.0, None), 0.0)
        return p_out

    def select_representative_days(self, df_hourly: pd.DataFrame) -> Dict[str, str]:
        """Select actual 2024 Hyderabad dates for Clear Peak, Median Typical, and Heavy Monsoon Overcast."""
        daily = (
            df_hourly.groupby("date")
            .agg(insolation_kwh_m2=("g_allsky_w_m2", lambda s: s.sum() / 1000.0))
            .reset_index()
            .sort_values("insolation_kwh_m2")
        )
        min_date = daily.iloc[0]["date"]
        p10_date = daily.iloc[int(0.10 * len(daily))]["date"]
        med_date = daily.iloc[len(daily) // 2]["date"]
        max_date = daily.iloc[-1]["date"]
        return {
            "clear_peak_day": max_date,
            "median_typical_day": med_date,
            "overcast_p10_day": p10_date,
            "extreme_monsoon_min_day": min_date,
        }

    def simulate_energy_trace(
        self,
        df_slice: pd.DataFrame,
        e_session_wh: float,
        sessions_per_day: float = 10.0,
        session_hours: Tuple[int, ...] = (9, 10, 11, 12, 13, 14, 15, 16, 17, 18),
        initial_soc: float = 0.50,
    ) -> Tuple[pd.DataFrame, Dict[str, float]]:
        """
        Simulate hourly PV harvesting, scheduled clinical-research load sessions, curtailment,
        and battery SoC bounds with exact step-by-step energy conservation.
        """
        df = df_slice.copy().reset_index(drop=True)
        g = df["g_allsky_w_m2"].to_numpy()
        t_amb = df["t_amb_c"].to_numpy()
        p_chg = self.harvested_power_w(g, t_amb)
        df["t_cell_c"] = self.pv_cell_temp_c(g, t_amb)
        df["p_harvest_w"] = p_chg

        e_curr = initial_soc * self.battery.e_nom_wh
        e_start = e_curr
        dt_h = 1.0

        # Allocate scheduled session demand evenly across active hours (if sessions_per_day == 10, 1/hr in 9..18)
        per_slot_wh = (e_session_wh * sessions_per_day) / len(session_hours) if sessions_per_day > 0 else 0.0

        records = []
        max_residual = 0.0
        for idx, row in df.iterrows():
            hr = int(row["hour"])
            e_in = float(row["p_harvest_w"]) * dt_h
            e_load_req = per_slot_wh if hr in session_hours else 0.0

            e_next, tel = self.battery.step_energy_balance(e_curr, e_in, e_load_req, dt_h)
            max_residual = max(max_residual, abs(tel["conservation_residual_wh"]))
            tel["timestamp"] = row["timestamp"]
            tel["g_allsky_w_m2"] = row["g_allsky_w_m2"]
            tel["t_amb_c"] = row["t_amb_c"]
            tel["p_harvest_w"] = row["p_harvest_w"]
            records.append(tel)
            e_curr = e_next

        trace_df = pd.DataFrame(records)
        total_harvest_wh = float(trace_df["e_charge_in_wh"].sum())
        total_curtailed_wh = float(trace_df["e_curtailed_wh"].sum())
        total_charge_loss_wh = float(trace_df["e_charge_loss_wh"].sum())
        total_self_dis_wh = float(trace_df["e_self_dis_wh"].sum())
        total_load_req_wh = float(trace_df["e_load_req_wh"].sum())
        total_supplied_wh = float(trace_df["e_supplied_wh"].sum())
        total_deficit_wh = float(trace_df["e_deficit_wh"].sum())
        n_days = max(1.0, len(trace_df) / 24.0)

        daily_demand_wh = e_session_wh * sessions_per_day
        mean_daily_harvest_wh = total_harvest_wh / n_days
        ear = (mean_daily_harvest_wh / daily_demand_wh) if daily_demand_wh > 0 else float("inf")

        # Global conservation check over entire simulation horizon
        delta_e_batt = e_curr - e_start
        net_flows = (
            total_harvest_wh
            - total_curtailed_wh
            - total_charge_loss_wh
            - total_self_dis_wh
            - total_supplied_wh
        )
        global_residual = delta_e_batt - net_flows

        summary = {
            "days_simulated": n_days,
            "mean_daily_insolation_kwh_m2": float(df["g_allsky_w_m2"].sum() / 1000.0 / n_days),
            "mean_daily_harvest_wh": mean_daily_harvest_wh,
            "mean_daily_curtailed_wh": total_curtailed_wh / n_days,
            "total_harvest_wh": total_harvest_wh,
            "total_curtailed_wh": total_curtailed_wh,
            "total_charge_loss_wh": total_charge_loss_wh,
            "total_self_discharge_wh": total_self_dis_wh,
            "total_load_req_wh": total_load_req_wh,
            "total_supplied_wh": total_supplied_wh,
            "total_deficit_wh": total_deficit_wh,
            "autonomy_fraction_supplied": (total_supplied_wh / total_load_req_wh) if total_load_req_wh > 0 else 1.0,
            "energy_autonomy_ratio_ear": ear,
            "sessions_supported_per_day_raw": mean_daily_harvest_wh / e_session_wh if e_session_wh > 0 else 0.0,
            "min_soc": float(trace_df["soc_next"].min()),
            "max_soc": float(trace_df["soc_next"].max()),
            "max_step_residual_wh": max_residual,
            "global_conservation_residual_wh": global_residual,
        }
        return trace_df, summary
