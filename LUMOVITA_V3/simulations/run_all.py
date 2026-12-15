"""Run all LUMOVITA V3.0 baseline simulations and execute pytest verification suite."""

import subprocess
import sys
from pathlib import Path

V3_ROOT = Path(__file__).resolve().parent.parent


import argparse

SIMULATION_PIPELINE = [
    ("Phase 1 Baseline", "run_baseline.py"),
    ("Phase 2A Adaptive Dosimetry", "run_adaptive_dosimetry.py"),
    ("Phase 2A Optical Optimization", "run_optical_optimization.py"),
    ("Phase 2A Optical Uncertainty", "run_optical_uncertainty.py"),
    ("Phase 2B Thermal Comparison", "run_thermal_comparison.py"),
    ("Phase 2B Thermal Faults", "run_thermal_faults.py"),
    ("Phase 2B Thermal Uncertainty", "run_thermal_uncertainty.py"),
    ("Phase 2C Energy Management", "run_energy_management.py"),
    ("Phase 3 Integrated Multiphysics Optimization", "run_integrated_optimization.py"),
    ("Phase 4 Integrated Robustness & Faults", "run_integrated_robustness.py"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="LUMOVITA V3.0 Reproducible Simulation & Test Runner")
    parser.add_argument(
        "--full",
        action="store_true",
        help="Re-run all Phases 1-4 computational experiments in addition to baseline + pytest.",
    )
    args = parser.parse_args()

    scripts = SIMULATION_PIPELINE if args.full else [SIMULATION_PIPELINE[0]]
    for idx, (label, script_name) in enumerate(scripts, start=1):
        print(f"=== {idx}. Running {label} ({script_name}) ===")
        res = subprocess.run([sys.executable, str(V3_ROOT / "simulations" / script_name)], check=False)
        if res.returncode != 0:
            return res.returncode

    print(f"\n=== {len(scripts) + 1}. Running Complete Automated Verification Tests (pytest) ===")
    res2 = subprocess.run([sys.executable, "-m", "pytest", "-v", str(V3_ROOT / "tests")], check=False)
    return res2.returncode


if __name__ == "__main__":
    raise SystemExit(main())
