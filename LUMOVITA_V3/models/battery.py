"""Battery storage, protection (PCM), and SoC energy-balance model for LUMOVITA V3.0."""

from dataclasses import dataclass
from typing import Dict, Any, Tuple
import numpy as np

from .config_loader import val


@dataclass
class BatteryState:
    soc: float
    energy_wh: float
    v_oc_v: float
    v_term_v: float


class BatteryPackModel:
    """1S2P Samsung INR18650-25R storage bank with DW01A + FS8205A PCM model."""

    def __init__(self, params: Dict[str, Any]):
        b = params["battery"]
        p = params["protection_pcm"]

        self.n_s = int(val(b, "cells_in_series"))
        self.n_p = int(val(b, "cells_in_parallel"))
        self.v_nom = val(b, "v_nom_v") * self.n_s
        self.v_max = val(b, "v_max_v") * self.n_s
        self.v_cutoff_system = val(b, "v_cutoff_system_v") * self.n_s
        self.v_cutoff_cell = val(b, "v_cutoff_cell_v") * self.n_s
        self.cap_ah = val(b, "cell_capacity_ah") * self.n_p
        self.dod_usable = val(b, "depth_of_discharge_usable")

        self.e_nom_wh = self.v_nom * self.cap_ah
        self.e_usable_wh = self.e_nom_wh * self.dod_usable
        self.soc_min_usable = 1.0 - self.dod_usable

        self.r_cell_dc = val(b, "cell_dc_internal_resistance_ohm")
        self.r_pack_cells = (self.r_cell_dc * self.n_s) / self.n_p

        self.eta_coulomb = val(b, "coulombic_efficiency")
        self.eta_charge_energy = val(b, "charge_energy_efficiency")
        self.self_discharge_per_day = val(b, "daily_self_discharge_fraction")

        # Protection PCM
        self.ovp_v = val(p, "ovp_v")
        self.uvp_v = val(p, "uvp_v")
        self.v_oi1_v = val(p, "v_oi1_ocp_v")
        self.r_fet_single = val(p, "fs8205a_single_fet_rdson_ohm")
        self.n_fet_pkg = int(val(p, "fs8205a_parallel_packages"))
        # Each FS8205A has two series FETs in the charge/discharge path
        self.r_pcm_total = (2.0 * self.r_fet_single) / self.n_fet_pkg
        self.r_total_pack = self.r_pack_cells + self.r_pcm_total
        self.i_ocp_typ_a = self.v_oi1_v / self.r_pcm_total
        self.i_ocp_min_a = p["v_oi1_ocp_v"]["uncertainty"][0] / (
            (2.0 * p["fs8205a_single_fet_rdson_ohm"]["uncertainty"][1]) / self.n_fet_pkg
        )

    def v_oc_from_soc(self, soc: float) -> float:
        """Piecewise-linear open-circuit voltage curve for Samsung 25R (NMC) at 25 C."""
        soc_pts = np.array([0.00, 0.05, 0.10, 0.20, 0.35, 0.50, 0.70, 0.85, 0.95, 1.00])
        voc_pts = np.array([2.50, 3.00, 3.25, 3.44, 3.55, 3.65, 3.82, 3.98, 4.12, 4.20])
        return float(np.interp(np.clip(soc, 0.0, 1.0), soc_pts, voc_pts))

    def terminal_voltage(self, soc: float, i_discharge_a: float = 0.0) -> float:
        """Terminal voltage accounting for 1S2P cell IR and PCM MOSFET drop."""
        return self.v_oc_from_soc(soc) - i_discharge_a * self.r_total_pack

    def step_energy_balance(
        self,
        e_stored_wh: float,
        e_charge_in_wh: float,
        e_load_req_wh: float,
        dt_hours: float,
    ) -> Tuple[float, Dict[str, float]]:
        """
        Advance battery stored energy by dt_hours with strict energy conservation:
        dE_stored = E_accepted - E_loss_charge - E_self_discharge - E_load_supplied
        Returns (new_e_stored_wh, step_telemetry_dict).
        """
        e_min = self.e_nom_wh * self.soc_min_usable
        e_max = self.e_nom_wh

        # Self-discharge over step
        e_self_dis = min(max(0.0, e_stored_wh - e_min), e_stored_wh * self.self_discharge_per_day * (dt_hours / 24.0))
        e_curr = e_stored_wh - e_self_dis

        # Solar energy charging into battery (with charge acceptance efficiency and curtailment)
        e_charge_effective = e_charge_in_wh * self.eta_charge_energy
        e_charge_loss = e_charge_in_wh - e_charge_effective

        headroom = max(0.0, e_max - e_curr)
        if e_charge_effective <= headroom:
            e_stored_gain = e_charge_effective
            e_curtailed_wh = 0.0
        else:
            e_stored_gain = headroom
            # Excess input power that could not be accepted by full battery
            e_curtailed_wh = (e_charge_effective - headroom) / self.eta_charge_energy
            e_charge_loss = (e_charge_in_wh - e_curtailed_wh) - e_stored_gain

        e_curr += e_stored_gain

        # Discharge demand
        available = max(0.0, e_curr - e_min)
        if e_load_req_wh <= available:
            e_supplied = e_load_req_wh
            e_deficit = 0.0
        else:
            e_supplied = available
            e_deficit = e_load_req_wh - available

        e_next = e_curr - e_supplied

        # Exact conservation residual:
        # e_next - e_stored_wh == e_charge_in_wh - e_curtailed_wh - e_charge_loss - e_self_dis - e_supplied
        residual = (e_next - e_stored_wh) - (
            e_charge_in_wh - e_curtailed_wh - e_charge_loss - e_self_dis - e_supplied
        )

        return e_next, {
            "e_prev_wh": e_stored_wh,
            "e_next_wh": e_next,
            "soc_next": e_next / self.e_nom_wh,
            "e_charge_in_wh": e_charge_in_wh,
            "e_stored_gain_wh": e_stored_gain,
            "e_charge_loss_wh": e_charge_loss,
            "e_curtailed_wh": e_curtailed_wh,
            "e_self_dis_wh": e_self_dis,
            "e_load_req_wh": e_load_req_wh,
            "e_supplied_wh": e_supplied,
            "e_deficit_wh": e_deficit,
            "conservation_residual_wh": residual,
        }
