"""Cached model and dataset bridge for LUMOVITA V3.0 Streamlit Research Laboratory."""

from pathlib import Path
from typing import Dict, Any
import pandas as pd
import streamlit as st

V3_ROOT = Path(__file__).resolve().parent.parent

from models.config_loader import load_parameters
from models.battery import BatteryPackModel
from models.electrical import ElectricalModel
from models.optical import OpticalModel
from models.thermal import ThermalModel
from models.energy_manager import EnergyManager
from models.integrated_optical_thermal import IntegratedOpticalThermalSimulator


@st.cache_data
def get_params() -> Dict[str, Any]:
    return load_parameters()


@st.cache_data
def load_csv_cached(rel_path: str) -> pd.DataFrame:
    return pd.read_csv(V3_ROOT / rel_path)


@st.cache_data
def load_nasa_hourly() -> pd.DataFrame:
    params = get_params()
    em = EnergyManager(params)
    return em.solar.load_nasa_power_hourly()


@st.cache_resource
def get_models() -> Dict[str, Any]:
    params = get_params()
    batt = BatteryPackModel(params)
    elec = ElectricalModel(params)
    opt = OpticalModel(params)
    therm = ThermalModel(params)
    em = EnergyManager(params)
    ith = IntegratedOpticalThermalSimulator(params)
    return {"params": params, "battery": batt, "elec": elec, "opt": opt, "therm": therm, "em": em, "ith": ith}
