"""Phase 2C: Adaptive Solar & Battery Energy Management Module (LUMOVITA V3.0).

Reuses NASA POWER 2024 Hyderabad hourly irradiance/temperature data, SolarAutonomyModel,
and BatteryPackModel to compare three strictly causal energy scheduling policies:
  1. fixed: Conventional open-loop clinic scheduling regardless of SoC or T_amb.
  2. battery_aware: Preserves 20% SoC reserve, sheds non-critical low-SoC load, applies
     phase 2B thermal-aware energy demand & <39.5 C gate (no PV anti-curtailment dispatch).
  3. adaptive_solar: Coordinates battery reserve, thermal gating, and causal live solar-surplus
     anti-curtailment dispatching (zero future weather peeking).

Supports aged/reduced battery capacity scaling (e_nom_wh * capacity_scale).
"""

from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd

from .battery import BatteryPackModel
from .solar import SolarAutonomyModel
from .adaptive_solar import AdaptiveSolarScheduler


class EnergyManager:
    """Three-strategy causal renewable energy and battery scheduling engine."""

    STRATEGIES = ("fixed", "battery_aware", "adaptive_solar")

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.battery = BatteryPackModel(params)
        self.solar = SolarAutonomyModel(params, self.battery)
        self.t_hs_limit_c = float(params["phase2b"]["t_hs_limit_c"]["value"])

    @staticmethod
    def find_worst_consecutive_low_solar_days(df_yr: pd.DataFrame, window_days: int = 5) -> Tuple[str, str, pd.DataFrame]:
        """Identify lowest consecutive N-day solar insolation window in 2024 dataset."""
        daily = (
            df_yr.groupby("date")
            .agg(insol_kwh_m2=("g_allsky_w_m2", lambda s: s.sum() / 1000.0))
            .reset_index()
            .sort_values("date")
            .reset_index(drop=True)
        )
        roll = daily["insol_kwh_m2"].rolling(window_days).sum()
        end_idx = int(roll.idxmin())
        start_idx = end_idx - window_days + 1
        d_start = str(daily.iloc[start_idx]["date"])
        d_end = str(daily.iloc[end_idx]["date"])
        df_win = df_yr[(df_yr["date"] >= d_start) & (df_yr["date"] <= d_end)].copy().reset_index(drop=True)
        return d_start, d_end, df_win

    def simulate(
        self,
        df_hourly: pd.DataFrame,
        strategy: str,
        target_sessions_per_day: int = 12,
        initial_soc: float = 0.60,
        capacity_scale: float = 1.0,
        t_amb_offset_c: float = 0.0,
        solar_scale: float = 1.0,
        critical_min_per_day: int = 4,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Execute causal hourly energy simulation with exact Wh conservation."""
        if strategy not in self.STRATEGIES:
            raise ValueError(f"Unknown scheduling strategy: {strategy}")

        df = df_hourly.copy().reset_index(drop=True)
        g = df["g_allsky_w_m2"].to_numpy() * float(solar_scale)
        t_amb_arr = df["t_amb_c"].to_numpy() + float(t_amb_offset_c)
        p_chg = self.solar.harvested_power_w(g, t_amb_arr)

        e_nom_eff = self.battery.e_nom_wh * float(capacity_scale)
        e_min_eff = e_nom_eff * self.battery.soc_min_usable
        e_curr = float(np.clip(initial_soc, 0.20, 1.0)) * e_nom_eff
        e_start = e_curr
        dt_h = 1.0

        # Spread requested sessions evenly inside 06:00..21:00 clinic hours (up to 16/day cleanly)
        clinic_hours = tuple(range(6, 6 + min(16, target_sessions_per_day)))
        n_crit = min(critical_min_per_day, target_sessions_per_day)

        deferred_queue = 0
        daily_done = 0
        prev_date = None

        completed = 0
        deferred_events = 0
        infeasible_energy = 0
        infeasible_thermal = 0
        depletion_events = 0
        max_step_res = 0.0

        rows = []
        for idx, row in df.iterrows():
            date_s = str(row["date"])
            if prev_date is not None and date_s != prev_date:
                deferred_queue = min(deferred_queue, 4)
                daily_done = 0
            prev_date = date_s

            hr = int(row["hour"])
            t_amb = float(t_amb_arr[idx])
            e_in = float(p_chg[idx]) * dt_h
            soc_now = e_curr / e_nom_eff
            in_slot = hr in clinic_hours
            therm_ok = t_amb < (self.t_hs_limit_c - 1.5)  # < 39.5 C safe threshold

            e_req = 0.0
            status = "IDLE"

            if strategy == "fixed":
                if in_slot:
                    e_ses = AdaptiveSolarScheduler.fixed_active_session_energy_wh()
                    if t_amb >= 40.5:
                        infeasible_thermal += 1
                        e_req = 0.10 * e_ses
                        status = "INFEASIBLE_THERMAL"
                    else:
                        e_req = e_ses
                        status = "FIXED_SLOT"
            else:
                e_ses = AdaptiveSolarScheduler.integrated_session_energy_wh(t_amb)
                want_n = (1 if in_slot else 0) + (1 if (deferred_queue > 0 and 6 <= hr <= 21) else 0)
                if want_n > 0:
                    if not therm_ok:
                        if in_slot:
                            deferred_queue += 1
                            deferred_events += 1
                        status = "DEFERRED_THERMAL"
                    else:
                        # Only battery headroom above reserve
                        if strategy == "battery_aware":
                            headroom_wh = max(0.0, e_curr - e_min_eff)
                            max_per_hr = 1  # No PV-surplus dual-slot acceleration
                        else:
                            # Causal live PV surplus utilization ahead of battery full curtailment
                            headroom_wh = max(0.0, e_curr + e_in * 0.90 - e_min_eff)
                            max_per_hr = 2 if (soc_now >= 0.80 or (e_in > e_ses and soc_now >= 0.65)) else 1

                        can_afford = int(headroom_wh // e_ses)
                        if soc_now < 0.28 and daily_done >= n_crit:
                            if in_slot:
                                deferred_queue += 1
                                deferred_events += 1
                            status = "SHED_RESERVE"
                        else:
                            n_exec = min(want_n, can_afford, max_per_hr)
                            if n_exec == 0:
                                if in_slot:
                                    infeasible_energy += 1
                                status = "INFEASIBLE_LOW_SOC"
                            else:
                                e_req = n_exec * e_ses
                                completed += n_exec
                                daily_done += n_exec
                                used_from_q = max(0, n_exec - (1 if in_slot else 0))
                                deferred_queue = max(0, deferred_queue - used_from_q)
                                status = f"{strategy.upper()}_RUN"
                elif (
                    strategy == "adaptive_solar"
                    and soc_now >= 0.88
                    and e_in > 0.35
                    and therm_ok
                    and deferred_queue > 0
                    and (6 <= hr <= 20)
                ):
                    e_req = e_ses
                    deferred_queue -= 1
                    completed += 1
                    status = "ADAPTIVE_SURPLUS_DISPATCH"

            # Conserved hourly energy balance using effective pack capacity
            e_self_dis = min(max(0.0, e_curr - e_min_eff), e_curr * self.battery.self_discharge_per_day * (dt_h / 24.0))
            ec = e_curr - e_self_dis
            e_chg_eff = e_in * self.battery.eta_charge_energy
            e_chg_loss = e_in - e_chg_eff
            room = max(0.0, e_nom_eff - ec)
            if e_chg_eff <= room:
                e_gain = e_chg_eff
                e_curt = 0.0
            else:
                e_gain = room
                e_curt = (e_chg_eff - room) / self.battery.eta_charge_energy
                e_chg_loss = (e_in - e_curt) - e_gain
            ec += e_gain

            avail = max(0.0, ec - e_min_eff)
            if e_req <= avail:
                e_sup = e_req
                e_def = 0.0
            else:
                e_sup = avail
                e_def = e_req - avail

            e_next = ec - e_sup
            res_wh = (e_next - e_curr) - (e_in - e_curt - e_chg_loss - e_self_dis - e_sup)
            max_step_res = max(max_step_res, abs(res_wh))

            if strategy == "fixed" and status == "FIXED_SLOT":
                if e_def <= 1e-6:
                    completed += 1
                else:
                    infeasible_energy += 1
                    depletion_events += 1
                    status = "BROWNOUT_LOW_SOC"
            elif (e_next / e_nom_eff) <= (self.battery.soc_min_usable + 1e-6) and e_req > 0:
                depletion_events += 1

            rows.append({
                "timestamp": row["timestamp"],
                "date": date_s,
                "hour": hr,
                "g_allsky_w_m2": float(g[idx]),
                "t_amb_c": t_amb,
                "e_charge_in_wh": e_in,
                "e_curtailed_wh": e_curt,
                "e_charge_loss_wh": e_chg_loss,
                "e_self_dis_wh": e_self_dis,
                "e_load_req_wh": e_req,
                "e_supplied_wh": e_sup,
                "e_deficit_wh": e_def,
                "soc_next": e_next / e_nom_eff,
                "status": status,
                "conservation_residual_wh": res_wh,
            })
            e_curr = e_next

        df_tr = pd.DataFrame(rows)
        tot_h = float(df_tr["e_charge_in_wh"].sum())
        tot_curt = float(df_tr["e_curtailed_wh"].sum())
        tot_loss = float(df_tr["e_charge_loss_wh"].sum())
        tot_sd = float(df_tr["e_self_dis_wh"].sum())
        tot_sup = float(df_tr["e_supplied_wh"].sum())
        tot_req = float(df_tr["e_load_req_wh"].sum())
        n_days = max(1.0, len(df_tr) / 24.0)

        glob_res = (e_curr - e_start) - (tot_h - tot_curt - tot_loss - tot_sd - tot_sup)
        req_count = int(round(target_sessions_per_day * n_days))
        util_wh = tot_h - tot_curt
        util_pct = (util_wh / tot_h * 100.0) if tot_h > 0 else 0.0
        ear = ((tot_h / n_days) / (tot_req / n_days)) if tot_req > 0 else float("inf")

        summary = {
            "strategy": strategy,
            "days_simulated": n_days,
            "capacity_scale": float(capacity_scale),
            "target_sessions_per_day": target_sessions_per_day,
            "requested_exposures": req_count,
            "completed_exposures": int(completed),
            "deferred_exposures": int(deferred_events),
            "infeasible_energy_exposures": int(infeasible_energy),
            "infeasible_thermal_exposures": int(infeasible_thermal),
            "total_infeasible_exposures": int(infeasible_energy + infeasible_thermal),
            "completion_rate_pct": (completed / max(1, req_count)) * 100.0,
            "solar_harvested_wh": tot_h,
            "solar_utilized_wh": util_wh,
            "solar_utilization_pct": util_pct,
            "curtailed_energy_wh": tot_curt,
            "total_electrical_consumed_wh": tot_sup,
            "energy_autonomy_ratio": ear,
            "battery_depletion_events": int(depletion_events),
            "min_soc_pct": float(df_tr["soc_next"].min() * 100.0),
            "mean_soc_pct": float(df_tr["soc_next"].mean() * 100.0),
            "final_soc_pct": float(df_tr["soc_next"].iloc[-1] * 100.0),
            "max_step_residual_wh": max_step_res,
            "global_conservation_residual_wh": float(glob_res),
        }
        return df_tr, summary
