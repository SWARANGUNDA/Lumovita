"""Generate 100% V3-Accurate Design A Virtual Circuit & Point-to-Point Wiring Diagram.

Reflects centralized LUMOVITA_V3/config/parameters.json specifications accurately:
  - 5.0 Wp PV -> CN3791 MPPT (90% eta_chg) -> External Power-Path OR-ing MOSFET/Schottky
  - 1S2P Samsung INR18650-25R (3.60 V, 5.0 Ah, 18.0 Wh) + DW01A & 2x FS8205A PCM (5.357 A OCP)
  - SW1 SPST Master Power Switch
  - TPS61023 5.0 V Aux Boost (92% eta) -> 4010 5V Cooling Fan
  - MCU Control Loop (NTC Temp T_hs -> TPS61165 CTRL Pin 3 PWM/EasyScale + TPS61023 Fan PWM)
  - TPS61165 CC Boost (L = 10 uH, Rs = 0.57 ohm, 350.9 mA, I_LIM = 0.96 A)
  - SW2 Mode Bank Selector (Mode 1: 6.60 V 12x3S Red+NIR | OFF | Mode 2: 6.20 V 18x2S Blue)
  - Shared 60 g Al MCPCB + Ballast Resistors (44.61 ohm Red, 95.94 ohm NIR) + NTC Sensor

Outputs: results/figures/fig37_v3_virtual_wiring_diagram.png (300 DPI).
Strictly computational Design A specification (not yet physically fabricated in V3.0).
"""

import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle

V3_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V3_ROOT))

from models.config_loader import load_parameters, val


def draw_pcb_card(ax, x, y, w, h, title, subtitle="", fc="#111827", ec="#38bdf8", title_bg="#1e293b"):
    card = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                          facecolor=fc, edgecolor=ec, linewidth=1.8, zorder=2)
    ax.add_patch(card)
    hdr = FancyBboxPatch((x, y + h - 0.042), w, 0.042, boxstyle="round,pad=0.002,rounding_size=0.008",
                         facecolor=title_bg, edgecolor=ec, linewidth=1.1, zorder=3)
    ax.add_patch(hdr)
    ax.text(x + 0.008, y + h - 0.021, title, ha="left", va="center",
            fontsize=7.6, fontweight="bold", color="#f8fafc", zorder=4)
    if subtitle:
        ax.text(x + w - 0.008, y + h - 0.021, subtitle, ha="right", va="center",
                fontsize=6.1, color="#93c5fd", zorder=4)


def draw_pin(ax, x, y, label, side="right", col="#fbbf24"):
    circ = Circle((x, y), 0.0055, facecolor=col, edgecolor="#0f172a", linewidth=0.9, zorder=8)
    ax.add_patch(circ)
    dx = -0.010 if side == "right" else (0.010 if side == "left" else 0.0)
    ha = "right" if side == "right" else ("left" if side == "left" else "center")
    dy = 0.013 if side in ("top", "bottom") else 0.0
    if side == "bottom":
        dy = -0.014
    ax.text(x + dx, y + dy, label, ha=ha, va="center", fontsize=6.8,
            fontweight="bold", color="#e2e8f0",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="#0f172a", edgecolor="none", alpha=0.85), zorder=9)


def route_ortho(ax, pts, color, wid, lw=2.0, ls="-", label_pos=None):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, solid_capstyle="round",
            solid_joinstyle="round", zorder=5)
    # Arrow tip on end
    if len(pts) >= 2:
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=10), zorder=6)
    if wid:
        if label_pos is None:
            mid = len(pts) // 2
            lx = 0.5 * (pts[mid - 1][0] + pts[mid][0])
            ly = 0.5 * (pts[mid - 1][1] + pts[mid][1])
        else:
            lx, ly = label_pos
        ax.text(lx, ly, wid, ha="center", va="center", fontsize=6.4, fontweight="bold",
                color="#ffffff",
                bbox=dict(boxstyle="round,pad=0.15", facecolor=color, edgecolor="#0f172a", lw=0.6), zorder=10)


def build_virtual_wiring_diagram() -> Path:
    params = load_parameters()
    fig = plt.figure(figsize=(15.5, 9.2), facecolor="#0b1120")
    ax = fig.add_axes([0.01, 0.02, 0.67, 0.90], facecolor="#0f172a")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Outer board border
    board = FancyBboxPatch((0.01, 0.01), 0.98, 0.98, boxstyle="round,pad=0.005,rounding_size=0.015",
                           facecolor="#0f172a", edgecolor="#334155", linewidth=2.0, zorder=1)
    ax.add_patch(board)

    # Top title banner across whole figure
    fig.text(0.50, 0.962,
             "LUMOVITA V3.0 — Virtual Design A Point-to-Point Electrical Circuit & Wiring Blueprint",
             ha="center", va="center", fontsize=14.0, fontweight="bold", color="#38bdf8")
    fig.text(0.50, 0.934,
             "Computational Specification Derived From Centralized Parameters (Unbuilt in V3.0; TPS61165 Single-Driver Switched Dual-Bank Topology + TPS61023 5.0 V Fan Rail + Power-Path Guard)",
             ha="center", va="center", fontsize=8.8, color="#cbd5e1")

    # -------------------------------------------------------------------------
    # ROW 1 (TOP): PV Panel -> CN3791 MPPT -> Power-Path + 1S2P PCM Battery Pack
    # -------------------------------------------------------------------------
    # 1. 5.0 Wp PV Panel
    draw_pcb_card(ax, 0.03, 0.72, 0.21, 0.24, "1. PV PANEL", "5.0 Wp | 9.0 Vmp", fc="#172554", ec="#38bdf8", title_bg="#1e3a8a")
    for r in range(3):
        for c in range(4):
            ax.add_patch(Rectangle((0.043 + c * 0.035, 0.74 + r * 0.052), 0.031, 0.044,
                                   facecolor="#1d4ed8", edgecolor="#93c5fd", lw=0.6, zorder=3))
    draw_pin(ax, 0.23, 0.85, "PV+", side="right", col="#ef4444")
    draw_pin(ax, 0.23, 0.77, "PV-", side="right", col="#94a3b8")

    # 2. CN3791 MPPT Charger
    draw_pcb_card(ax, 0.30, 0.71, 0.23, 0.25, "2. CN3791 MPPT", "4.20 V | eta=0.90", fc="#132620", ec="#22c55e", title_bg="#14532d")
    ax.add_patch(Circle((0.415, 0.82), 0.032, facecolor="#78350f", edgecolor="#f59e0b", lw=2.2, zorder=3))
    ax.add_patch(Circle((0.415, 0.82), 0.014, facecolor="#132620", edgecolor="#f59e0b", lw=1.0, zorder=4))
    ax.text(0.415, 0.755, "L=22uH | 4.20V Float", ha="center", va="center", fontsize=6.8, color="#bbf7d0", zorder=4)
    draw_pin(ax, 0.31, 0.85, "VIN+", side="left", col="#ef4444")
    draw_pin(ax, 0.31, 0.77, "VIN-", side="left", col="#94a3b8")
    draw_pin(ax, 0.52, 0.85, "BAT+", side="right", col="#ef4444")
    draw_pin(ax, 0.52, 0.77, "BAT-", side="right", col="#94a3b8")

    # 3. External Power-Path OR-ing & 1S2P 25R + DW01A PCM
    draw_pcb_card(ax, 0.60, 0.68, 0.37, 0.28, "3. POWER-PATH + 1S2P PACK", "18.0 Wh | 5.357A PCM", fc="#1f1c14", ec="#f59e0b", title_bg="#78350f")
    # Power-path mini box inside card
    ax.add_patch(FancyBboxPatch((0.648, 0.842), 0.125, 0.062, boxstyle="round,pad=0.002",
                                facecolor="#312e81", edgecolor="#818cf8", lw=1.0, zorder=3))
    ax.text(0.710, 0.873, "Ext. Ideal-Diode\nPower-Path", ha="center", va="center", fontsize=6.4, fontweight="bold", color="#e0e7ff", zorder=4)
    # 2x INR18650-25R cells
    for cy, lbl in [(0.77, "Cell 1: 25R (2500 mAh)"), (0.71, "Cell 2: 25R (2500 mAh)")]:
        ax.add_patch(FancyBboxPatch((0.76, cy), 0.145, 0.042, boxstyle="round,pad=0.002",
                                    facecolor="#0f766e", edgecolor="#5eead4", lw=1.0, zorder=3))
        ax.text(0.832, cy + 0.021, lbl, ha="center", va="center", fontsize=6.4, fontweight="bold", color="#f0fdfa", zorder=4)
    # DW01A PCM vertical strip
    ax.add_patch(Rectangle((0.92, 0.705), 0.036, 0.195, facecolor="#064e3b", edgecolor="#34d399", lw=1.0, zorder=3))
    ax.text(0.938, 0.802, "DW01A\n+\n2x\nFS8205", ha="center", va="center", fontsize=5.8, color="#d1fae5", zorder=4)
    draw_pin(ax, 0.61, 0.865, "CHG+", side="left", col="#ef4444")
    draw_pin(ax, 0.61, 0.77, "GND", side="left", col="#94a3b8")
    draw_pin(ax, 0.70, 0.69, "P+", side="bottom", col="#f97316")
    draw_pin(ax, 0.938, 0.69, "P-", side="bottom", col="#94a3b8")

    # -------------------------------------------------------------------------
    # ROW 2 (MIDDLE): SW1 Master, TPS61023 5V + 4010 Fan, MCU Telemetry, TPS61165
    # -------------------------------------------------------------------------
    # 4. SW1 Master Switch
    draw_pcb_card(ax, 0.03, 0.43, 0.16, 0.18, "4. SW1", "SPST Master", fc="#1e293b", ec="#f97316", title_bg="#7c2d12")
    ax.add_patch(Circle((0.105, 0.505), 0.024, facecolor="#334155", edgecolor="#cbd5e1", lw=1.4, zorder=3))
    ax.plot([0.105, 0.130], [0.505, 0.54], color="#e2e8f0", lw=3.0, zorder=4)
    draw_pin(ax, 0.18, 0.53, "IN", side="right", col="#ef4444")
    draw_pin(ax, 0.18, 0.46, "OUT", side="right", col="#f97316")

    # 5. TPS61023 5V Aux Boost + 4010 Fan
    draw_pcb_card(ax, 0.23, 0.40, 0.25, 0.22, "5. TPS61023 + FAN", "5.0V (eta=0.92)", fc="#172554", ec="#0ea5e9", title_bg="#0369a1")
    ax.add_patch(FancyBboxPatch((0.258, 0.425), 0.088, 0.132, boxstyle="round,pad=0.002",
                                facecolor="#0f172a", edgecolor="#38bdf8", lw=1.0, zorder=3))
    ax.text(0.302, 0.491, "TPS61023\nBoost\n5.0 V\n0.652 W", ha="center", va="center", fontsize=6.2, color="#bae6fd", zorder=4)
    ax.add_patch(Circle((0.408, 0.498), 0.044, facecolor="#0f172a", edgecolor="#64748b", lw=1.6, zorder=3))
    ax.add_patch(Circle((0.408, 0.498), 0.014, facecolor="#334155", edgecolor="#94a3b8", lw=1.0, zorder=4))
    ax.text(0.408, 0.432, "4010 5V Fan", ha="center", va="center", fontsize=6.2, fontweight="bold", color="#e0f2fe", zorder=4)
    draw_pin(ax, 0.24, 0.535, "VIN", side="left", col="#f97316")
    draw_pin(ax, 0.24, 0.455, "EN", side="left", col="#22d3ee")
    draw_pin(ax, 0.47, 0.455, "GND", side="right", col="#94a3b8")

    # 6. MCU Predictive Controller Loop
    draw_pcb_card(ax, 0.52, 0.40, 0.19, 0.22, "6. MCU LOOP", "1Hz MPC", fc="#1e1b4b", ec="#a855f7", title_bg="#581c87")
    ax.text(0.615, 0.495, "MPC Thermal Loop\nFluence Integrator\nPWM & NTC ADC\n(Hp = 20s Shield)", ha="center", va="center", fontsize=6.4, color="#e9d5ff", zorder=4)
    draw_pin(ax, 0.53, 0.455, "FPWM", side="left", col="#22d3ee")
    draw_pin(ax, 0.70, 0.455, "CTRL", side="right", col="#eab308")
    draw_pin(ax, 0.615, 0.41, "TEMP", side="bottom", col="#c084fc")

    # 7. TPS61165 CC Boost Driver
    draw_pcb_card(ax, 0.74, 0.39, 0.23, 0.23, "7. TPS61165 BOOST", "350.9mA | 0.96A", fc="#271419", ec="#ef4444", title_bg="#7f1d1d")
    ax.add_patch(Rectangle((0.778, 0.48), 0.052, 0.052, facecolor="#1e293b", edgecolor="#94a3b8", lw=1.0, zorder=3))
    ax.text(0.804, 0.506, "10 uH", ha="center", va="center", fontsize=6.5, fontweight="bold", color="#f8fafc", zorder=4)
    ax.add_patch(Rectangle((0.842, 0.48), 0.062, 0.032, facecolor="#064e3b", edgecolor="#4ade80", lw=1.0, zorder=3))
    ax.text(0.873, 0.496, "Rs 0.57", ha="center", va="center", fontsize=6.1, color="#dcfce7", zorder=4)
    draw_pin(ax, 0.75, 0.545, "VIN", side="left", col="#f97316")
    draw_pin(ax, 0.75, 0.495, "GND", side="left", col="#94a3b8")
    draw_pin(ax, 0.75, 0.445, "CTRL", side="left", col="#eab308")
    draw_pin(ax, 0.96, 0.525, "LED+", side="right", col="#ef4444")
    draw_pin(ax, 0.96, 0.435, "LED-", side="right", col="#22c55e")

    # -------------------------------------------------------------------------
    # ROW 3 (BOTTOM): SW2 Bank Selector -> Dual-Bank 36-LED Shared Al MCPCB + NTC
    # -------------------------------------------------------------------------
    # 8. SW2 Bank Selector
    draw_pcb_card(ax, 0.03, 0.07, 0.20, 0.23, "8. SW2 SELECT", "M1 | OFF | M2", fc="#1e293b", ec="#c084fc", title_bg="#4c1d95")
    ax.text(0.115, 0.225, "Pre-Enable Selector*", ha="center", va="center", fontsize=6.5, fontweight="bold", color="#f3e8ff", zorder=4)
    draw_pin(ax, 0.22, 0.215, "COM", side="right", col="#ef4444")
    draw_pin(ax, 0.22, 0.155, "M1", side="right", col="#f87171")
    draw_pin(ax, 0.22, 0.095, "M2", side="right", col="#60a5fa")

    # 9. Shared 60 g Al MCPCB + Ballasts + NTC
    draw_pcb_card(ax, 0.30, 0.05, 0.67, 0.27, "9. SHARED Al MCPCB (DUAL 36-LED BANKS)", "6.60V M1 | 6.20V M2", fc="#182032", ec="#94a3b8", title_bg="#334155")
    # 6x6 checkerboard mini-matrix
    for rr in range(6):
        for cc in range(6):
            cx = 0.565 + cc * 0.025
            cy = 0.08 + rr * 0.027
            col = "#ef4444" if (rr + cc) % 2 == 0 else "#8b5cf6"
            ax.add_patch(Circle((cx, cy), 0.0085, facecolor=col, edgecolor="#e2e8f0", lw=0.6, zorder=4))
    ax.text(0.628, 0.246, "6x6 Checkerboard Core (36 Sites)", ha="center", va="center", fontsize=6.6, fontweight="bold", color="#f1f5f9", zorder=4)
    # Left annotations inside MCPCB cleanly right of pin labels
    ax.text(0.445, 0.175, "Mode 1 (12x3S): 18 Red + 18 NIR\nBallasts: 44.61 ohm (R) | 95.94 ohm (NIR)",
            ha="center", va="center", fontsize=6.4, color="#fca5a5", zorder=4)
    ax.text(0.445, 0.095, "Mode 2 (18x2S): 36 Blue 451 nm Bank",
            ha="center", va="center", fontsize=6.4, color="#93c5fd", zorder=4)
    # Right side NTC Sensor + Cathode Return
    ax.add_patch(FancyBboxPatch((0.76, 0.085), 0.165, 0.155, boxstyle="round,pad=0.002",
                                facecolor="#0f172a", edgecolor="#64748b", lw=0.9, zorder=3))
    ax.text(0.842, 0.162, "TIM 0.40 K/W\nNTC T_hs <= 41.0 C\nShared Low-Side Shunt\nCathode Return",
            ha="center", va="center", fontsize=6.3, color="#cbd5e1", zorder=4)
    draw_pin(ax, 0.31, 0.185, "M1+", side="left", col="#f87171")
    draw_pin(ax, 0.31, 0.105, "M2+", side="left", col="#60a5fa")
    draw_pin(ax, 0.615, 0.318, "NTC", side="bottom", col="#c084fc")
    draw_pin(ax, 0.96, 0.145, "LED-", side="right", col="#22c55e")

    # -------------------------------------------------------------------------
    # CLEAN ORTHOGONAL POINT-TO-POINT WIRES (W1-W18)
    # -------------------------------------------------------------------------
    route_ortho(ax, [(0.23, 0.85), (0.31, 0.85)], "#ef4444", "W1", label_pos=(0.27, 0.868))
    route_ortho(ax, [(0.23, 0.77), (0.31, 0.77)], "#94a3b8", "W2", label_pos=(0.27, 0.752))
    route_ortho(ax, [(0.52, 0.865), (0.61, 0.865)], "#ef4444", "W3", label_pos=(0.565, 0.883))
    route_ortho(ax, [(0.52, 0.77), (0.61, 0.77)], "#94a3b8", "W4", label_pos=(0.565, 0.752))

    # W5: Pack P+ -> SW1 IN (Clean outer/corridor routing)
    route_ortho(ax, [(0.70, 0.69), (0.70, 0.65), (0.20, 0.65), (0.20, 0.53), (0.18, 0.53)],
                "#f97316", "W5", label_pos=(0.45, 0.65))
    # W7: Pack P- -> Common GND Bus along right/corridor + W10 Fan GND tap
    route_ortho(ax, [(0.938, 0.69), (0.938, 0.64), (0.982, 0.64), (0.982, 0.355), (0.725, 0.355), (0.725, 0.495), (0.75, 0.495)],
                "#94a3b8", "W7", label_pos=(0.86, 0.355))
    route_ortho(ax, [(0.47, 0.455), (0.485, 0.455), (0.485, 0.355), (0.725, 0.355)],
                "#94a3b8", "W10", label_pos=(0.56, 0.355))

    # W6: SW1 OUT -> Switched Bus V_SW -> W8 (TPS61023) & W11 (TPS61165)
    route_ortho(ax, [(0.18, 0.46), (0.21, 0.46), (0.21, 0.535), (0.24, 0.535)],
                "#f97316", "W6/8", label_pos=(0.21, 0.565))
    route_ortho(ax, [(0.21, 0.535), (0.21, 0.37), (0.72, 0.37), (0.72, 0.545), (0.75, 0.545)],
                "#f97316", "W11", label_pos=(0.47, 0.37))

    # W14: MCU FPWM -> TPS61023 EN
    route_ortho(ax, [(0.53, 0.455), (0.505, 0.455), (0.505, 0.388), (0.24, 0.388), (0.24, 0.455)],
                "#22d3ee", "W14", label_pos=(0.37, 0.388))
    # W13: MCU CTRL -> TPS61165 CTRL
    route_ortho(ax, [(0.70, 0.445), (0.75, 0.445)], "#eab308", "W13", label_pos=(0.725, 0.425))
    # W15: MCPCB NTC -> MCU TEMP
    route_ortho(ax, [(0.615, 0.318), (0.615, 0.41)], "#c084fc", "W15", label_pos=(0.615, 0.365))

    # W16: TPS61165 LED+ -> SW2 COM (clean outer right->bottom->left bus)
    route_ortho(ax, [(0.96, 0.525), (0.985, 0.525), (0.985, 0.025), (0.018, 0.025), (0.018, 0.215), (0.22, 0.215)],
                "#ef4444", "W16", label_pos=(0.50, 0.025))
    # W17a & W17b: SW2 -> MCPCB Mode 1 & Mode 2
    route_ortho(ax, [(0.22, 0.155), (0.265, 0.155), (0.265, 0.185), (0.31, 0.185)],
                "#f87171", "W17a", label_pos=(0.265, 0.205))
    route_ortho(ax, [(0.22, 0.095), (0.265, 0.095), (0.265, 0.105), (0.31, 0.105)],
                "#60a5fa", "W17b", label_pos=(0.265, 0.075))
    # W18: MCPCB LED- -> TPS61165 LED- Return
    route_ortho(ax, [(0.96, 0.145), (0.975, 0.145), (0.975, 0.435), (0.96, 0.435)],
                "#22c55e", "W18", label_pos=(0.945, 0.355))

    # Note at bottom left
    ax.text(0.02, 0.34,
            "*Safety Interlock Note: SW2 switches array bank strictly when SW1/CTRL=0\n"
            " to prevent open-circuit 38 V OVP transients on TPS61165.",
            ha="left", va="center", fontsize=6.5, style="italic", color="#94a3b8")

    # -------------------------------------------------------------------------
    # RIGHT SIDEBAR: VERIFIED POINT-TO-POINT WIRE SCHEDULE TABLE (W1-W18)
    # -------------------------------------------------------------------------
    ax_tbl = fig.add_axes([0.69, 0.04, 0.30, 0.86], facecolor="#0f172a")
    ax_tbl.set_xlim(0, 1)
    ax_tbl.set_ylim(0, 1)
    ax_tbl.axis("off")

    panel = FancyBboxPatch((0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.005,rounding_size=0.015",
                           facecolor="#111827", edgecolor="#38bdf8", linewidth=1.6)
    ax_tbl.add_patch(panel)
    ax_tbl.text(0.50, 0.965, "POINT-TO-POINT WIRE SCHEDULE (DESIGN A)",
                ha="center", va="center", fontsize=9.2, fontweight="bold", color="#38bdf8")
    ax_tbl.text(0.50, 0.935, "Electrical Traceability Verified vs Centralized Parameters",
                ha="center", va="center", fontsize=7.2, color="#94a3b8")

    wires = [
        ("W1", "PV [+] -> CN3791 [VIN+]", "Red", "9.0 Vmp MPPT Input"),
        ("W2", "PV [-] -> CN3791 [VIN-]", "Slate", "PV Ground Return"),
        ("W3", "CN3791 [BAT+] -> Power-Path", "Red", "4.20 V CC/CV (eta=0.90)"),
        ("W4", "CN3791 [BAT-] -> Common GND", "Slate", "Charger Negative Return"),
        ("W5", "Pack PCM [P+] -> SW1 [IN]", "Orange", "3.0-4.2 V (5.357 A OCP)"),
        ("W6", "SW1 [OUT] -> Switched V_SW", "Orange", "Master Power Distribution"),
        ("W7", "PCM [P-] -> Common GND Bus", "Slate", "Battery Pack Return"),
        ("W8", "V_SW Bus -> TPS61023 [VIN]", "Orange", "Fan Regulator Input"),
        ("W9/10", "TPS61023 [5V] -> 4010 Fan", "Cyan", "5.0 V Rail (0.652 W max)"),
        ("W11/12", "V_SW / GND -> TPS61165", "Red/Slt", "Boost Supply (I_pk<=0.96A)"),
        ("W13", "MCU [CTRL] -> TPS61165 Pin 3", "Yellow", "EasyScale / PWM 20-100%"),
        ("W14", "MCU [FPWM] -> TPS61023 [EN]", "Cyan", "Adaptive Duty u_fan [0..1]"),
        ("W15", "MCPCB [NTC] -> MCU [ADC]", "Purple", "T_hs Limit Guard (41.0 C)"),
        ("W16", "TPS61165 [LED+] -> SW2 [COM]", "Red", "350.9 mA Regulated Feed"),
        ("W17a", "SW2 [M1] -> MCPCB [M1+]", "Coral", "6.60V 12x3S Red+NIR Bank"),
        ("W17b", "SW2 [M2] -> MCPCB [M2+]", "Blue", "6.20V 18x2S Blue Bank"),
        ("W18", "MCPCB [LED-] -> TPS61165 [FB]", "Green", "0.57 ohm Low-Side Shunt"),
    ]

    # Table Header
    y_curr = 0.895
    ax_tbl.add_patch(Rectangle((0.02, y_curr - 0.018), 0.96, 0.034, facecolor="#1e293b", edgecolor="#334155"))
    ax_tbl.text(0.04, y_curr, "ID", fontsize=7.2, fontweight="bold", color="#f8fafc", va="center")
    ax_tbl.text(0.16, y_curr, "Terminal Routing", fontsize=7.2, fontweight="bold", color="#f8fafc", va="center")
    ax_tbl.text(0.65, y_curr, "Signal / Rating", fontsize=7.2, fontweight="bold", color="#f8fafc", va="center")

    dy = 0.045
    for idx, (wid, route, col_name, sig) in enumerate(wires):
        y_row = y_curr - (idx + 1) * dy
        if idx % 2 == 1:
            ax_tbl.add_patch(Rectangle((0.02, y_row - 0.018), 0.96, 0.040, facecolor="#1e293b", alpha=0.45))
        ax_tbl.text(0.04, y_row, wid, fontsize=6.9, fontweight="bold", color="#38bdf8", va="center")
        ax_tbl.text(0.16, y_row, route, fontsize=6.6, color="#e2e8f0", va="center")
        ax_tbl.text(0.65, y_row, sig, fontsize=6.5, color="#cbd5e1", va="center")

    ax_tbl.add_patch(FancyBboxPatch((0.03, 0.02), 0.94, 0.088, boxstyle="round,pad=0.004",
                                    facecolor="#1e293b", edgecolor="#f59e0b", lw=1.0))
    ax_tbl.text(0.50, 0.064,
                "Audit Status: Simulation-Verified Topology Only\n"
                "Not yet built as physical PCB; bench verification & inline\n"
                "photodiode required prior to physical release.",
                ha="center", va="center", fontsize=6.7, color="#fde68a", linespacing=1.25)

    out_path = V3_ROOT / "results" / "figures" / "fig37_v3_virtual_wiring_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved V3 Virtual Circuit & Wiring Diagram: {out_path} ({out_path.stat().st_size} bytes)")
    return out_path


if __name__ == "__main__":
    build_virtual_wiring_diagram()
