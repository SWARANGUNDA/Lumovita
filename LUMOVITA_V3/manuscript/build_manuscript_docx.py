"""Convert LUMOVITA_FINAL_MANUSCRIPT.md + key V3.0 300 DPI figures into formatted DOCX."""

from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

V3_ROOT = Path(__file__).resolve().parent.parent
MD_PATH = V3_ROOT / "manuscript" / "LUMOVITA_FINAL_MANUSCRIPT.md"
DOCX_PATH = V3_ROOT / "manuscript" / "LUMOVITA_FINAL_MANUSCRIPT.docx"
FIG_DIR = V3_ROOT / "results" / "figures"


def main() -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(10.5)

    text = MD_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("# "):
            p = doc.add_heading(line[2:].strip(), level=0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=2)
        elif line.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---"):
            # Markdown table block
            tbl_lines = [line]
            i += 2  # skip separator row
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            headers = [c.strip() for c in tbl_lines[0].strip("|").split("|")]
            tbl = doc.add_table(rows=1, cols=len(headers))
            tbl.style = "Light Grid Accent 1"
            for ci, h in enumerate(headers):
                tbl.rows[0].cells[ci].text = h
            for row_s in tbl_lines[1:]:
                cells = [c.strip() for c in row_s.strip("|").split("|")]
                rc = tbl.add_row().cells
                for ci, val_s in enumerate(cells[: len(headers)]):
                    rc[ci].text = val_s
            continue
        elif line.startswith("- "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        elif line.strip() == "---":
            pass
        elif line.strip():
            doc.add_paragraph(line.strip())
        i += 1

    # Append Key Research Figures Appendix cleanly
    doc.add_page_break()
    doc.add_heading("Manuscript Figures Appendix (Generated Directly From Verified CSV Datasets)", level=1)
    key_figs = [
        ("fig5_wavelength_irradiance_maps.png", "Figure 1. Wavelength-specific 2D spatial irradiance distributions (660 nm, 850 nm, 451 nm) at z = 50 mm, pitch = 8 mm."),
        ("fig14_thermal_control_architecture.png", "Figure 2. Integrated optical-thermal predictive closed-loop control architecture with separated plant telemetry channel."),
        ("fig15_temperature_time_comparison.png", "Figure 3. Dynamic heatsink and LED junction trajectories across 5 thermal strategies under 35°C and 25->37°C step ambients."),
        ("fig25_adaptive_solar_scheduling.png", "Figure 4. Full-year 2024 Hyderabad NASA POWER solar SoC, curtailment, and annual completed vs infeasible exposure comparison."),
        ("fig26_integrated_multiobjective_comparison.png", "Figure 5. Wavelength-fair checkerboard Pareto frontier (CV% vs energy) and 4-architecture evolution comparison under stress."),
        ("fig27_consolidated_uncertainty.png", "Figure 6. Consolidated Monte Carlo optical irradiance, peak heatsink temperature, and solar Energy Autonomy Ratio intervals."),
    ]
    for fname, cap in key_figs:
        fp = FIG_DIR / fname
        if fp.exists():
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.add_run().add_picture(str(fp), width=Inches(6.2))
            p_cap = doc.add_paragraph(cap)
            p_cap.runs[0].italic = True
            p_cap.runs[0].font.size = Pt(9.0)

    doc.save(DOCX_PATH)
    print(f"Saved formatted DOCX -> {DOCX_PATH} ({DOCX_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
