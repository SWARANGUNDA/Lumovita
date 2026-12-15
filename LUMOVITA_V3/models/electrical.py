"""Electrical power conversion, diode physics, branch sharing, and protection audit for LUMOVITA V3.0."""

from typing import Dict, Any, List, Tuple
import numpy as np

from .config_loader import val


class ElectricalModel:
    """Physics-based electrical subsystem model for LUMOVITA V3.0."""

    V_THERMAL_25C = 0.02585  # kT/q at 298.15 K (V)

    def __init__(self, params: Dict[str, Any]):
        self.params = params
        self.drv = params["drivers"]["tps61165"]
        self.fan_drv = params["drivers"]["aux_fan_tps61023"]
        self.leds = params["leds"]
        self.thermal = params["thermal_network"]

        self.v_ref = val(self.drv, "v_ref_v")
        self.r_sense = val(self.drv, "r_sense_ohm")
        self.i_out_bulk = self.v_ref / self.r_sense  # 0.35088 A nominal

        # Worst-case bulk current tolerance: Vref +/- 2%, Rsense +/- 1%
        vref_lo, vref_hi = self.drv["v_ref_v"]["uncertainty"]
        rs_lo, rs_hi = self.drv["r_sense_ohm"]["uncertainty"]
        self.i_out_min = vref_lo / rs_hi
        self.i_out_max = vref_hi / rs_lo

        self.f_sw = val(self.drv, "f_sw_hz")
        self.inductor_l = val(self.drv, "inductor_l_h")
        self.inductor_dcr = val(self.drv, "inductor_dcr_ohm")
        self.diode_vf = val(self.drv, "diode_ss34_vf_v")
        self.t_sw_overlap = val(self.drv, "t_sw_overlap_s")
        self.i_q_drv = val(self.drv, "i_q_switching_a")
        self.i_lim_typ = val(self.drv, "i_lim_typ_a")
        self.i_lim_min = val(self.drv, "i_lim_min_a")
        self.v_ovp = val(self.drv, "v_ovp_typ_v")

        # Auxiliary fan power (5V regulated via TPS61023)
        self.p_fan_mech = val(self.thermal, "fan_voltage_v") * val(self.thermal, "fan_current_a")
        self.eta_fan_boost = val(self.fan_drv, "efficiency")
        self.p_fan_batt = self.p_fan_mech / self.eta_fan_boost
        self.p_fan_boost_loss = self.p_fan_batt - self.p_fan_mech

    def led_vf(self, channel: str, i_f_a: float, t_j_c: float = 25.0) -> float:
        """
        Datasheet-anchored Shockley + series-resistance forward voltage model:
        Vf(If, Tj) = Vf_ref + n*Vt*ln(If/I_ref) + Rs*(If - I_ref) + dVf/dT*(Tj - 25)
        """
        spec = self.leds[channel]
        v_ref = val(spec, "v_f_ref_v")
        i_ref = val(spec, "i_ref_a")
        r_s = val(spec, "r_s_ohm")
        dvf_dt = val(spec, "dvf_dt_v_per_c")
        n_ideal = 2.0
        vf = (
            v_ref
            + n_ideal * self.V_THERMAL_25C * np.log(max(i_f_a, 1e-6) / i_ref)
            + r_s * (i_f_a - i_ref)
            + dvf_dt * (t_j_c - 25.0)
        )
        return float(max(0.5, vf))

    def led_radiant_flux_w(self, channel: str, i_f_a: float, t_j_c: float = 25.0) -> Tuple[float, float, float]:
        """
        Compute single-LED (p_elec_w, phi_e_w, wpe) with strict energy conservation (0 < wpe < 1).
        Uses datasheet WPE at I_ref, low-current factor when I_f < 0.5*I_ref, and thermal roll-off.
        """
        spec = self.leds[channel]
        v_f = self.led_vf(channel, i_f_a, t_j_c)
        p_elec = i_f_a * v_f

        i_ref = val(spec, "i_ref_a")
        p_elec_ref = val(spec, "v_f_ref_v") * i_ref
        wpe_ref = val(spec, "phi_e_ref_w") / p_elec_ref

        if i_f_a < 0.5 * i_ref:
            low_factor = val(spec, "wpe_low_current_factor")
            # Smooth interpolation between low_factor at ~20-30mA and 1.0 at I_ref
            wpe_base = wpe_ref * low_factor
        else:
            wpe_base = wpe_ref

        alpha_t = val(spec, "thermal_droop_per_c")
        t_factor = max(0.2, 1.0 - alpha_t * max(0.0, t_j_c - 25.0))
        wpe = float(np.clip(wpe_base * t_factor, 0.01, 0.90))
        phi_e = p_elec * wpe
        return p_elec, phi_e, wpe

    def rds_on_tps61165(self, v_in_v: float) -> float:
        """Linear interpolation of TPS61165 typical switch RDS(on) from 3.0V (0.70 ohm) to >=3.6V (0.30 ohm)."""
        r30 = val(self.drv, "rds_on_3v0_ohm")
        r36 = val(self.drv, "rds_on_3v6_ohm")
        return float(np.interp(v_in_v, [3.0, 3.6, 4.2], [r30, r36, r36 * 0.90]))

    def tps61165_loss_model(self, v_in_v: float, v_out_rail_v: float, i_out_a: float) -> Dict[str, float]:
        """
        Self-consistent steady-state analytical boost switching loss model.
        Note: v_out_rail_v is the LED/ballast rail; actual boost V_out = v_out_rail_v + V_ref (0.200 V).
        """
        v_boost_out = v_out_rail_v + self.v_ref
        p_out_total = v_boost_out * i_out_a

        # Fixed-point iteration for duty cycle and losses
        eta = 0.88
        r_ds = self.rds_on_tps61165(v_in_v)
        for _ in range(8):
            p_in_est = p_out_total / max(eta, 0.30)
            i_in_avg = p_in_est / v_in_v
            # CCM boost duty cycle with diode drop
            d = 1.0 - (v_in_v * eta) / (v_boost_out + self.diode_vf)
            d = float(np.clip(d, 0.05, 0.95))

            delta_i_l = (v_in_v * d) / (self.f_sw * self.inductor_l)
            i_rms_sq = i_in_avg**2 + (delta_i_l**2) / 12.0

            p_cond_fet = d * i_rms_sq * r_ds
            p_ind_dcr = i_rms_sq * self.inductor_dcr
            p_diode = i_out_a * self.diode_vf
            p_sw = 0.5 * (v_boost_out + self.diode_vf) * i_in_avg * self.t_sw_overlap * self.f_sw
            p_q = v_in_v * self.i_q_drv

            p_losses = p_cond_fet + p_ind_dcr + p_diode + p_sw + p_q
            eta = p_out_total / (p_out_total + p_losses)

        i_peak = i_in_avg + 0.5 * delta_i_l
        p_in_total = p_out_total + p_losses

        return {
            "v_in_v": v_in_v,
            "v_boost_out_v": v_boost_out,
            "i_out_a": i_out_a,
            "duty_cycle": d,
            "i_in_avg_a": i_in_avg,
            "delta_i_l_a": delta_i_l,
            "i_peak_a": i_peak,
            "p_out_total_w": p_out_total,
            "p_cond_fet_w": p_cond_fet,
            "p_ind_dcr_w": p_ind_dcr,
            "p_diode_w": p_diode,
            "p_sw_w": p_sw,
            "p_q_w": p_q,
            "p_driver_loss_w": p_losses,
            "p_in_w": p_in_total,
            "efficiency": eta,
            "within_typ_ilim": i_peak < self.i_lim_typ,
            "within_min_ilim": i_peak < self.i_lim_min,
            "within_v_ovp": v_boost_out < self.v_ovp,
        }

    def analyze_design_a_mode1(self, t_j_c: float = 25.0) -> Dict[str, Any]:
        """
        Design A Mode 1 (Red 660nm + NIR 850nm):
        12 parallel branches of 3S LEDs (6 Red branches, 6 NIR branches) on regulated boost rail.
        Enforces exact KVL: P_led + P_ballast == V_rail * I_total.
        """
        v_rail = val(self.params["drivers"], "mode1_boost_v_out_v")
        i_branch_nom = self.i_out_bulk / 12.0

        vf_red_1 = self.led_vf("red_660", i_branch_nom, t_j_c)
        vf_nir_1 = self.led_vf("nir_850", i_branch_nom, t_j_c)
        vf_red_3s = 3.0 * vf_red_1
        vf_nir_3s = 3.0 * vf_nir_1

        r_bal_red = (v_rail - vf_red_3s) / i_branch_nom
        r_bal_nir = (v_rail - vf_nir_3s) / i_branch_nom

        p_elec_red_1, phi_red_1, wpe_red = self.led_radiant_flux_w("red_660", i_branch_nom, t_j_c)
        p_elec_nir_1, phi_nir_1, wpe_nir = self.led_radiant_flux_w("nir_850", i_branch_nom, t_j_c)

        p_led_red = 18.0 * p_elec_red_1
        p_led_nir = 18.0 * p_elec_nir_1
        p_led_total = p_led_red + p_led_nir

        p_bal_red = 6.0 * (v_rail - vf_red_3s) * i_branch_nom
        p_bal_nir = 6.0 * (v_rail - vf_nir_3s) * i_branch_nom
        p_bal_total = p_bal_red + p_bal_nir

        p_sense = self.v_ref * self.i_out_bulk
        kvl_residual = (p_led_total + p_bal_total) - (v_rail * self.i_out_bulk)

        # Evaluate across battery voltage range [3.00, 3.60, 4.20]
        voltages = [3.00, 3.60, 4.20]
        operating_points = {
            f"v_{v:.2f}v": self.tps61165_loss_model(v, v_rail, self.i_out_bulk)
            for v in voltages
        }
        nom_pt = operating_points["v_3.60v"]

        # Branch current imbalance under +/- 5% Vf manufacturing spread (worst case: 1 Red branch -5%, others +5%)
        i_red_hi = (v_rail - 0.95 * vf_red_3s) / r_bal_red
        i_red_lo = (v_rail - 1.05 * vf_red_3s) / r_bal_red
        imbalance_pct = ((i_red_hi - i_branch_nom) / i_branch_nom) * 100.0

        return {
            "topology": "Design A Mode 1 (12 x 3S: 6 Red + 6 NIR)",
            "v_rail_v": v_rail,
            "i_total_a": self.i_out_bulk,
            "i_branch_nom_a": i_branch_nom,
            "vf_red_1_v": vf_red_1,
            "vf_nir_1_v": vf_nir_1,
            "r_bal_red_ohm": r_bal_red,
            "r_bal_nir_ohm": r_bal_nir,
            "p_led_red_w": p_led_red,
            "p_led_nir_w": p_led_nir,
            "p_led_total_w": p_led_total,
            "p_bal_red_w": p_bal_red,
            "p_bal_nir_w": p_bal_nir,
            "p_bal_total_w": p_bal_total,
            "p_sense_w": p_sense,
            "kvl_residual_w": kvl_residual,
            "phi_red_1_w": phi_red_1,
            "phi_nir_1_w": phi_nir_1,
            "phi_total_w": 18.0 * (phi_red_1 + phi_nir_1),
            "wpe_red": wpe_red,
            "wpe_nir": wpe_nir,
            "p_th_leds_w": p_led_total - 18.0 * (phi_red_1 + phi_nir_1),
            "p_drv_in_nom_w": nom_pt["p_in_w"],
            "p_drv_loss_nom_w": nom_pt["p_driver_loss_w"],
            "eta_drv_nom": nom_pt["efficiency"],
            "p_fan_batt_w": self.p_fan_batt,
            "p_sys_total_nom_w": nom_pt["p_in_w"] + self.p_fan_batt,
            "i_batt_nom_a": (nom_pt["p_in_w"] + self.p_fan_batt) / 3.60,
            "i_batt_min_v_a": (operating_points["v_3.00v"]["p_in_w"] + self.p_fan_batt) / 3.00,
            "red_branch_imbalance_5pct_vf": imbalance_pct,
            "i_red_hi_a": i_red_hi,
            "i_red_lo_a": i_red_lo,
            "operating_points": operating_points,
        }

    def analyze_design_a_mode2_blue(self, t_j_c: float = 25.0) -> Dict[str, Any]:
        """
        Design A Mode 2 (Blue 450/451 nm):
        18 parallel branches of 2S LEDs (36 Blue LEDs total) on 6.20 V boost rail.
        Chosen specifically so peak inductor current stays within TPS61165 switch limit even at 3.00 V!
        """
        v_rail = val(self.params["drivers"], "mode2_blue_boost_v_out_v")
        i_branch_nom = self.i_out_bulk / 18.0

        vf_blue_1 = self.led_vf("blue_450", i_branch_nom, t_j_c)
        vf_blue_2s = 2.0 * vf_blue_1
        r_bal_blue = (v_rail - vf_blue_2s) / i_branch_nom

        p_elec_blue_1, phi_blue_1, wpe_blue = self.led_radiant_flux_w("blue_450", i_branch_nom, t_j_c)
        p_led_total = 36.0 * p_elec_blue_1
        p_bal_total = 18.0 * (v_rail - vf_blue_2s) * i_branch_nom
        p_sense = self.v_ref * self.i_out_bulk
        kvl_residual = (p_led_total + p_bal_total) - (v_rail * self.i_out_bulk)

        voltages = [3.00, 3.60, 4.20]
        operating_points = {
            f"v_{v:.2f}v": self.tps61165_loss_model(v, v_rail, self.i_out_bulk)
            for v in voltages
        }
        nom_pt = operating_points["v_3.60v"]

        return {
            "topology": "Design A Mode 2 (18 x 2S Blue: 36 LEDs)",
            "v_rail_v": v_rail,
            "i_total_a": self.i_out_bulk,
            "i_branch_nom_a": i_branch_nom,
            "vf_blue_1_v": vf_blue_1,
            "r_bal_blue_ohm": r_bal_blue,
            "p_led_total_w": p_led_total,
            "p_bal_total_w": p_bal_total,
            "p_sense_w": p_sense,
            "kvl_residual_w": kvl_residual,
            "phi_blue_1_w": phi_blue_1,
            "phi_total_w": 36.0 * phi_blue_1,
            "wpe_blue": wpe_blue,
            "p_th_leds_w": p_led_total - 36.0 * phi_blue_1,
            "p_drv_in_nom_w": nom_pt["p_in_w"],
            "p_drv_loss_nom_w": nom_pt["p_driver_loss_w"],
            "eta_drv_nom": nom_pt["efficiency"],
            "p_fan_batt_w": self.p_fan_batt,
            "p_sys_total_nom_w": nom_pt["p_in_w"] + self.p_fan_batt,
            "i_batt_nom_a": (nom_pt["p_in_w"] + self.p_fan_batt) / 3.60,
            "i_batt_min_v_a": (operating_points["v_3.00v"]["p_in_w"] + self.p_fan_batt) / 3.00,
            "operating_points": operating_points,
        }

    def analyze_design_b_infeasible_reference(self, t_j_c: float = 25.0) -> Dict[str, Any]:
        """
        Design B High-Power Reference Case (Infeasible on TPS61165 & 5A PCM):
        Mode 1: 18S Red (GH CSSPM1.24 @ 350mA) + 18S NIR (SFH 4710 @ 350mA) on separate boost drivers.
        """
        i_str = self.i_out_bulk
        vf_red_1 = self.led_vf("red_660", i_str, t_j_c)
        vf_nir_1 = self.led_vf("nir_850", i_str, t_j_c)

        v_red_str = 18.0 * vf_red_1
        v_nir_str = 18.0 * vf_nir_1

        p_elec_r1, phi_r1, wpe_r = self.led_radiant_flux_w("red_660", i_str, t_j_c)
        p_elec_n1, phi_n1, wpe_n = self.led_radiant_flux_w("nir_850", i_str, t_j_c)

        pt_red = self.tps61165_loss_model(3.60, v_red_str, i_str)
        pt_nir = self.tps61165_loss_model(3.60, v_nir_str, i_str)

        p_sys = pt_red["p_in_w"] + pt_nir["p_in_w"] + self.p_fan_batt
        i_batt = p_sys / 3.60

        return {
            "topology": "Design B Infeasible Reference (18S Red + 18S NIR @ 350.9 mA)",
            "v_red_str_v": v_red_str,
            "v_nir_str_v": v_nir_str,
            "p_led_red_w": 18.0 * p_elec_r1,
            "p_led_nir_w": 18.0 * p_elec_n1,
            "p_led_total_w": 18.0 * (p_elec_r1 + p_elec_n1),
            "phi_red_1_w": phi_r1,
            "phi_nir_1_w": phi_n1,
            "phi_total_w": 18.0 * (phi_r1 + phi_n1),
            "p_th_leds_w": 18.0 * ((p_elec_r1 - phi_r1) + (p_elec_n1 - phi_n1)),
            "i_peak_red_a": pt_red["i_peak_a"],
            "i_peak_nir_a": pt_nir["i_peak_a"],
            "v_boost_red_v": pt_red["v_boost_out_v"],
            "v_boost_nir_v": pt_nir["v_boost_out_v"],
            "p_sys_total_nom_w": p_sys,
            "i_batt_nom_a": i_batt,
            "feasible_tps61165_red": pt_red["within_typ_ilim"] and pt_red["within_v_ovp"],
            "feasible_tps61165_nir": pt_nir["within_typ_ilim"] and pt_nir["within_v_ovp"],
            "feasible_5a_pcm": i_batt < 5.0,
        }

    def max_tps61165_current_a(
        self, v_in_v: float, v_out_rail_v: float, use_min_ilim: bool = True
    ) -> float:
        """
        Compute maximum allowable output current (A) keeping TPS61165 peak inductor current
        <= guaranteed minimum (0.96 A) or typical (1.20 A) switch current limit.
        """
        i_lim = self.i_lim_min if use_min_ilim else self.i_lim_typ
        lo, hi = 0.01, 0.80
        for _ in range(32):
            mid = 0.5 * (lo + hi)
            pt = self.tps61165_loss_model(v_in_v, v_out_rail_v, mid)
            if pt["i_peak_a"] <= i_lim and pt["within_v_ovp"]:
                lo = mid
            else:
                hi = mid
        return float(lo)

    def evaluate_mode_at_operating_point(
        self,
        mode: str,
        i_total_a: float,
        v_batt_v: float,
        t_j_c: float = 25.0,
        include_fan: bool = True,
        fan_power_batt_w: float = None,
        fan_power_loss_w: float = None,
    ) -> Dict[str, Any]:
        """
        Evaluate Design A Mode 1 (Red+NIR) or Mode 2 (Blue) at arbitrary drive current,
        battery terminal voltage, and LED junction temperature for adaptive dosimetry.
        """
        if mode == "mode1":
            v_rail = val(self.params["drivers"], "mode1_boost_v_out_v")
            i_branch = i_total_a / 12.0
            p_r1, phi_r1, wpe_r = self.led_radiant_flux_w("red_660", i_branch, t_j_c)
            p_n1, phi_n1, wpe_n = self.led_radiant_flux_w("nir_850", i_branch, t_j_c)
            p_led = 18.0 * (p_r1 + p_n1)
            phi_total = 18.0 * (phi_r1 + phi_n1)
            vf_r3 = 3.0 * self.led_vf("red_660", i_branch, t_j_c)
            vf_n3 = 3.0 * self.led_vf("nir_850", i_branch, t_j_c)
            p_bal = 6.0 * max(0.0, v_rail - vf_r3) * i_branch + 6.0 * max(0.0, v_rail - vf_n3) * i_branch
            p_th_leds = p_led - phi_total
        elif mode == "mode2_blue":
            v_rail = val(self.params["drivers"], "mode2_blue_boost_v_out_v")
            i_branch = i_total_a / 18.0
            p_b1, phi_b1, wpe_b = self.led_radiant_flux_w("blue_450", i_branch, t_j_c)
            p_led = 36.0 * p_b1
            phi_total = 36.0 * phi_b1
            vf_b2 = 2.0 * self.led_vf("blue_450", i_branch, t_j_c)
            p_bal = 18.0 * max(0.0, v_rail - vf_b2) * i_branch
            p_th_leds = p_led - phi_total
            phi_r1, phi_n1, wpe_r, wpe_n = 0.0, 0.0, 0.0, 0.0
        else:
            raise ValueError(f"Unknown mode: {mode}")

        pt = self.tps61165_loss_model(v_batt_v, v_rail, i_total_a)
        p_sense = self.v_ref * i_total_a
        # Effective enclosure heat: driver losses + ballast + sense + fan boost loss
        if fan_power_batt_w is not None and fan_power_loss_w is not None:
            p_fan_in = float(fan_power_batt_w)
            p_fan_loss = float(fan_power_loss_w)
        else:
            p_fan_loss = self.p_fan_boost_loss if include_fan else 0.0
            p_fan_in = self.p_fan_batt if include_fan else 0.0
        p_encl = pt["p_driver_loss_w"] + p_bal + p_sense + p_fan_loss
        p_sys_batt = pt["p_in_w"] + p_fan_in
        out_p_led = p_led
        out_p_fan = p_fan_in

        out = {
            "mode": mode,
            "v_rail_v": v_rail,
            "i_total_a": i_total_a,
            "p_led_w": p_led,
            "p_bal_w": p_bal,
            "p_sense_w": p_sense,
            "p_th_leds_w": p_th_leds,
            "p_encl_w": p_encl,
            "phi_total_w": phi_total,
            "p_drv_in_w": pt["p_in_w"],
            "p_fan_batt_w": out_p_fan,
            "p_sys_batt_w": p_sys_batt,
            "i_batt_a": p_sys_batt / max(v_batt_v, 2.5),
            "i_peak_a": pt["i_peak_a"],
            "within_min_ilim": pt["within_min_ilim"],
            "within_typ_ilim": pt["within_typ_ilim"],
            "efficiency": pt["efficiency"],
        }
        if mode == "mode1":
            out.update({"phi_red_1_w": phi_r1, "phi_nir_1_w": phi_n1, "wpe_red": wpe_r, "wpe_nir": wpe_n})
        else:
            out.update({"phi_blue_1_w": phi_b1, "wpe_blue": wpe_b})
        return out
