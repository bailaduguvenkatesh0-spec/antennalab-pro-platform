"""Document (DOCX/PDF), PCB (KiCad), and EM Solver (NEC-2/openEMS) export generators."""

from __future__ import annotations

import io
import math
import os
from datetime import datetime, timezone
from typing import Any

if os.environ.get("VERCEL") and "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image as RLImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.data.antennas_catalog import ANTENNAS_BY_ID, DIRECTIONAL_ANTENNAS, OMNIDIRECTIONAL_ANTENNAS
from app.data.formulas_catalog import FORMULA_CATEGORIES
from app.data.materials_and_learning import LEARNING_MODULE, SUBSTRATE_MATERIALS
from app.engines.antennas import calculate_antenna
from app.engines.patterns import generate_radiation_pattern
from app.engines.rf_and_matching import calculate_impedance_matching, calculate_link_budget


def generate_kicad_footprint(design_result: dict[str, Any]) -> str:
    """Generate a KiCad-compatible .kicad_mod microstrip patch footprint or wire-pad layout."""
    atype = design_result.get("antenna_type", "microstrip_patch")
    freq_mhz = design_result.get("wave", {}).get("frequency_mhz", 2400.0)
    dims = design_result.get("dimensions", {})

    if "patch_width_W" in dims and "patch_length_L" in dims:
        w = dims["patch_width_W"]["mm"]
        l = dims["patch_length_L"]["mm"]
        y0 = dims.get("inset_feed_y0", {}).get("mm", l * 0.28)
        w50 = dims.get("feedline_width_w0", {}).get("mm", 3.0)  # Synthesized Hammerstad 50-ohm width
        notch = 1.0
        half_w = w / 2.0
        half_l = l / 2.0
        inset_y = -half_l + y0
        feed_x = w50 / 2.0
        lg = dims.get("min_ground_length_Lg", {}).get("mm", l + 10.0)
        wg = dims.get("min_ground_width_Wg", {}).get("mm", w + 10.0)

        return f"""(footprint "ANT_{atype.upper()}_{freq_mhz:.0f}MHz" (version 20221018) (generator "AntennaLabPro")
  (layer "F.Cu")
  (descr "Analytical rectangular microstrip patch @ {freq_mhz:.2f} MHz. W={w:.3f}mm L={l:.3f}mm y0={y0:.3f}mm. Verify 50-ohm line width for your stackup.")
  (attr smd)
  (fp_text reference "ANT1" (at 0 {-half_l - 4.0:.3f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (fp_text value "{freq_mhz:.1f}MHz_Patch" (at 0 {half_l + 4.0:.3f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (fp_poly (pts
    (xy {-half_w:.3f} {-half_l:.3f})
    (xy {-half_w:.3f} {half_l:.3f})
    (xy {half_w:.3f} {half_l:.3f})
    (xy {half_w:.3f} {-half_l:.3f})
    (xy {feed_x + notch:.3f} {-half_l:.3f})
    (xy {feed_x + notch:.3f} {inset_y:.3f})
    (xy {feed_x:.3f} {inset_y:.3f})
    (xy {feed_x:.3f} {-half_l - 6.0:.3f})
    (xy {-feed_x:.3f} {-half_l - 6.0:.3f})
    (xy {-feed_x:.3f} {inset_y:.3f})
    (xy {-feed_x - notch:.3f} {inset_y:.3f})
    (xy {-feed_x - notch:.3f} {-half_l:.3f})
  ) (layer "F.Cu") (width 0.0) (fill solid))
  (pad "1" smd rect (at 0 {-half_l - 5.0:.3f}) (size {w50:.3f} 2.000) (layers "F.Cu" "F.Mask"))
  (fp_rect (start {-wg/2:.3f} {-lg/2:.3f}) (end {wg/2:.3f} {lg/2:.3f}) (layer "F.CrtYd") (width 0.15))
  (fp_text user "Keepout: Solid B.Cu GND plane min {wg:.2f} x {lg:.2f} mm; verify trace width with KiCad Calculator" (at 0 {half_l + 7.0:.3f}) (layer "User.Comments") (effects (font (size 0.8 0.8) (thickness 0.12))))
)
"""
    return f"""(footprint "ANT_{atype.upper()}_{freq_mhz:.0f}MHz_FEED" (version 20221018) (generator "AntennaLabPro")
  (layer "F.Cu")
  (descr "50-ohm SMA edge-launch feed footprint for {atype} @ {freq_mhz:.2f} MHz")
  (pad "1" thru_hole circle (at 0 0) (size 2.2 2.2) (drill 1.1) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole rect (at -2.54 0) (size 2.0 2.0) (drill 1.0) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole rect (at 2.54 0) (size 2.0 2.0) (drill 1.0) (layers "*.Cu" "*.Mask"))
)
"""


def generate_nec2_deck(design_result: dict[str, Any]) -> str:
    """Export an executable NEC-2 (.nec) Method-of-Moments input deck for wire antennas."""
    atype = design_result.get("antenna_type", "half_wave_dipole")
    freq_mhz = design_result.get("wave", {}).get("frequency_mhz", 433.0)
    dims = design_result.get("dimensions", {})

    lines = [
        f"CM AntennaLab Pro NEC-2 Export: {atype} @ {freq_mhz:.3f} MHz",
        "CM Verify wire radius, boom corrections, and convergence in 4nec2 / xnec2c",
        "CE",
    ]
    if atype in ("dipole", "half_wave_dipole"):
        half_l = dims.get("practical_arm_length", {}).get("m", 0.165)
        lines += [
            f"GW 1 21 0.0 {-half_l:.5f} 0.0 0.0 {half_l:.5f} 0.0 0.001",
            "GE 0",
            "EX 0 1 11 0 1.0 0.0",
        ]
    elif atype in ("quarter_wave_monopole", "monopole", "whip", "ground_plane"):
        key = "practical_monopole_length" if "practical_monopole_length" in dims else (
            "vertical_radiator_length" if "vertical_radiator_length" in dims else "whip_length_practical"
        )
        h_m = dims.get(key, {}).get("m", 0.165)
        lines += [
            f"GW 1 15 0.0 0.0 0.0 0.0 0.0 {h_m:.5f} 0.001",
            "GE 1",
            "GN 1",
            "EX 0 1 1 0 1.0 0.0",
        ]
    elif atype == "yagi_uda":
        r_half = dims["reflector_length"]["m"] / 2.0
        d_half = dims["driven_element_length"]["m"] / 2.0
        s_refl = dims["reflector_spacing"]["m"]
        s_dir = dims["director_spacing"]["m"]
        n_tot = int(dims.get("total_elements", 5))
        lines.append(f"GW 1 15 {-s_refl:.5f} {-r_half:.5f} 0.0 {-s_refl:.5f} {r_half:.5f} 0.0 0.002")
        lines.append(f"GW 2 15 0.0 {-d_half:.5f} 0.0 0.0 {d_half:.5f} 0.0 0.002")
        dir_half = dims["director_1_length"]["m"] / 2.0
        for idx in range(n_tot - 2):
            x_pos = (idx + 1) * s_dir
            lines.append(f"GW {idx+3} 15 {x_pos:.5f} {-dir_half:.5f} 0.0 {x_pos:.5f} {dir_half:.5f} 0.0 0.002")
        lines += ["GE 0", "EX 0 2 8 0 1.0 0.0"]
    else:
        lam = design_result.get("wave", {}).get("wavelength_m", 0.125)
        lines += [
            f"CM Placeholder half-wave reference wire for {atype} (use openEMS 3D FDTD for aperture/PCB antennas)",
            f"GW 1 21 0.0 {-0.24*lam:.5f} 0.0 0.0 {0.24*lam:.5f} 0.0 0.001",
            "GE 0",
            "EX 0 1 11 0 1.0 0.0",
        ]

    lines += [
        f"FR 0 1 0 0 {freq_mhz:.4f} 0.0",
        "RP 0 37 73 1000 0.0 0.0 5.0 5.0",
        "EN",
    ]
    return "\n".join(lines) + "\n"


def generate_openems_script(design_result: dict[str, Any]) -> str:
    """Export an openEMS Octave/MATLAB FDTD simulation starter script."""
    atype = design_result.get("antenna_type", "microstrip_patch")
    freq_hz = design_result.get("wave", {}).get("frequency_hz", 2.45e9)
    dims = design_result.get("dimensions", {})
    sub = design_result.get("substrate", {"er": 4.4, "thickness_mm": 1.6, "loss_tangent": 0.02})
    w_mm = dims.get("patch_width_W", {}).get("mm", 37.26)
    l_mm = dims.get("patch_length_L", {}).get("mm", 28.80)
    y0_mm = dims.get("inset_feed_y0", {}).get("mm", 9.0)

    return f"""% openEMS 3D FDTD Starter Script — Generated by AntennaLab Pro
% Antenna: {atype} | Target f0 = {freq_hz/1e6:.2f} MHz
% NOTE: Full-wave EM verification script for openEMS (run in Octave/MATLAB with openEMS installed).

close all; clear; clc;
physical_constants;
unit = 1e-3; % mm

f0 = {freq_hz:.3e};
fc = 0.4 * f0;

patch.width  = {w_mm:.3f};
patch.length = {l_mm:.3f};
patch.inset_y0 = {y0_mm:.3f};
substrate.epsR = {sub.get('er', 4.4):.4f};
substrate.tand = {sub.get('loss_tangent', 0.02):.5f};
substrate.thickness = {sub.get('thickness_mm', 1.6):.3f};
substrate.kappa = substrate.tand * 2*pi*f0 * EPS0 * substrate.epsR;

FDTD = InitFDTD('NrTS', 30000, 'EndCriteria', 1e-4);
FDTD = SetGaussExcite(FDTD, f0, fc);
FDTD = SetBoundaryCond(FDTD, {{'MUR','MUR','MUR','MUR','MUR','MUR'}});

CSX = InitCSX();
CSX = AddMetal(CSX, 'patch');
CSX = AddBox(CSX, 'patch', 10, [-patch.width/2 -patch.length/2 substrate.thickness], [patch.width/2 patch.length/2 substrate.thickness]);
CSX = AddMetal(CSX, 'gnd');
CSX = AddBox(CSX, 'gnd', 10, [-patch.width -patch.length 0], [patch.width patch.length 0]);
CSX = AddMaterial(CSX, 'substrate');
CSX = SetMaterialProperty(CSX, 'substrate', 'Epsilon', substrate.epsR, 'Kappa', substrate.kappa);
CSX = AddBox(CSX, 'substrate', 1, [-patch.width -patch.length 0], [patch.width patch.length substrate.thickness]);

fprintf('Configured openEMS model for %s @ %.2f MHz (W=%.2f mm, L=%.2f mm).\\n', '{atype}', f0/1e6, patch.width, patch.length);
"""


def _render_polar_chart_png(pattern_data: dict[str, Any]) -> bytes:
    """Render a crisp dual E-plane / H-plane polar pattern PNG in memory."""
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.6), subplot_kw={"projection": "polar"})
    angles_rad = np.radians(pattern_data["e_plane"]["angles_deg"])
    e_db = np.array(pattern_data["e_plane"]["norm_db"])
    h_db = np.array(pattern_data["h_plane"]["norm_db"])

    for ax, vals, title, color in (
        (axes[0], e_db, "E-Plane Normalized Gain (dB)", "#0d1b38"),
        (axes[1], h_db, "H-Plane Normalized Gain (dB)", "#0d9488"),
    ):
        ax.plot(angles_rad, vals, color=color, linewidth=1.8)
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        ax.set_ylim(-40, 0)
        ax.set_yticks([-40, -30, -20, -10, 0])
        ax.set_title(title, fontsize=9.5, fontweight="bold", pad=10)
        ax.grid(True, linestyle="--", alpha=0.5)

    fig.suptitle(
        f"{pattern_data['antenna_type'].replace('_', ' ').title()} — Ideal Analytical Radiation Pattern",
        fontsize=10.5,
        fontweight="bold",
        color="#12264d",
    )
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _prepare_report_context(report_req: dict[str, Any]) -> dict[str, Any]:
    atype = report_req.get("antenna_type", "microstrip_patch")
    freq = float(report_req.get("frequency", 2450.0))
    unit = str(report_req.get("frequency_unit", "MHz"))
    params = dict(report_req.get("params", {}))
    params["frequency"] = freq
    params["frequency_unit"] = unit

    design = calculate_antenna(atype, params)
    pat_type = atype if atype in ("dipole", "half_wave_dipole", "monopole", "quarter_wave_monopole", "yagi_uda", "microstrip_patch", "helical", "horn", "parabolic_dish", "phased_array") else "dipole"
    pattern = generate_radiation_pattern(pat_type, params)
    matching = calculate_impedance_matching(
        r_load=float(design["performance"].get("impedance_real_ohm", 50.0)),
        x_load=float(design["performance"].get("impedance_imag_ohm", 0.0)),
        z0=float(params.get("z0_ohm", 50.0)),
        freq_value=freq,
        freq_unit=unit,
    )
    link = calculate_link_budget(
        freq_value=freq,
        freq_unit=unit,
        distance_km=float(report_req.get("distance_km", 1.5)),
        tx_power_dbm=float(report_req.get("tx_power_dbm", 19.0)),
        tx_gain_dbi=float(design["performance"].get("gain_ieee_dbi", 2.15)),
        rx_gain_dbi=float(report_req.get("rx_gain_dbi", 2.15)),
        rx_sensitivity_dbm=float(report_req.get("rx_sensitivity_dbm", -103.0)),
    )
    polar_png = _render_polar_chart_png(pattern)
    return {
        "title": report_req.get("title", "Antenna Engineering Design & Formula Technical Report"),
        "author": report_req.get("author", "AntennaLab Pro RF Engineering Team"),
        "antenna_info": ANTENNAS_BY_ID.get(atype, ANTENNAS_BY_ID["half_wave_dipole"]),
        "design": design,
        "pattern": pattern,
        "matching": matching,
        "link": link,
        "polar_png": polar_png,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def generate_docx_report(report_req: dict[str, Any]) -> bytes:
    """Generate a complete 19-section Word (.docx) Antenna Engineering Report & Formula Book."""
    ctx = _prepare_report_context(report_req)
    doc = Document()

    navy = RGBColor(0x0D, 0x1B, 0x38)
    teal = RGBColor(0x0D, 0x94, 0x88)

    def add_h1(text: str):
        h = doc.add_heading(text, level=1)
        for r in h.runs:
            r.font.color.rgb = navy

    # 1. Cover Page
    p = doc.add_paragraph()
    p.alignment = 1
    run = p.add_run("\n\nANTENNALAB PRO — ENGINEERING TECHNICAL REPORT\n")
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = navy
    sub_run = p.add_run(f"\n{ctx['title']}\n\n")
    sub_run.bold = True
    sub_run.font.size = Pt(15)
    sub_run.font.color.rgb = teal
    meta_run = p.add_run(
        f"Target Antenna: {ctx['antenna_info']['name']}\n"
        f"Operating Frequency: {ctx['design']['wave']['frequency_mhz']:.3f} MHz "
        f"(lambda = {ctx['design']['wave']['wavelength_mm']:.2f} mm)\n"
        f"Prepared By: {ctx['author']}\n"
        f"Generated: {ctx['generated_utc']}\n"
    )
    meta_run.font.size = Pt(11)
    doc.add_page_break()

    # 2. Abstract
    add_h1("2. Abstract")
    doc.add_paragraph(
        f"This engineering report documents the electromagnetic theory, mathematical formulation, analytical dimensioning, "
        f"impedance matching, far-field radiation characteristics, and RF link-budget performance of a "
        f"{ctx['antenna_info']['name']} operating at {ctx['design']['wave']['frequency_mhz']:.3f} MHz. "
        "All analytical calculations use dimensionally consistent SI equations and explicitly distinguish ideal/empirical "
        "closed-form predictions from full-wave NEC-2 or openEMS electromagnetic simulations."
    )

    # 3. Introduction
    add_h1("3. Introduction to Antenna Engineering")
    doc.add_paragraph(
        "An antenna is a reciprocal electromagnetic transducer coupling guided transmission-line waves into radiated "
        "free-space electromagnetic waves. Key performance metrics include resonant frequency, input impedance Z_in = R + jX, "
        "VSWR, radiation efficiency e_cd, directivity D, IEEE/realized gain (dBi/dBd), polarization, and beamwidth."
    )

    # 4. Antenna Classification
    add_h1("4. Antenna Classification")
    doc.add_paragraph("Antennas are grouped into Omnidirectional (360 deg azimuth coverage) and Directional (focused high-gain beams).")

    # 5. Omnidirectional Antennas (Full Reference Profiles)
    add_h1("5. Omnidirectional Antennas (10 Complete Engineering Profiles)")
    for idx, a in enumerate(OMNIDIRECTIONAL_ANTENNAS, start=1):
        doc.add_heading(f"5.{idx} {a['name']}", level=2)
        doc.add_paragraph(f"Definition: {a['definition']}")
        doc.add_paragraph(f"Working Principle: {a['working_principle']}")
        doc.add_paragraph(f"Construction: {a['construction']}")
        doc.add_paragraph(f"Radiation Pattern: {a['radiation_pattern']}")
        doc.add_paragraph("Key Equations: " + "  |  ".join(a["formulas"]))
        doc.add_paragraph("Design Parameters: " + "; ".join(a["design_parameters"]))
        doc.add_paragraph("Advantages: " + "; ".join(a["advantages"]))
        doc.add_paragraph("Disadvantages: " + "; ".join(a["disadvantages"]))
        doc.add_paragraph("Applications: " + ", ".join(a["applications"]))
        doc.add_paragraph("Design Procedure: " + " ".join(a["design_procedure"]))
        doc.add_paragraph(f"Practical Solved Example: {a['practical_example']}")

    # 6. Directional Antennas (Full Reference Profiles)
    add_h1("6. Directional Antennas (10 Complete Engineering Profiles)")
    for idx, a in enumerate(DIRECTIONAL_ANTENNAS, start=1):
        doc.add_heading(f"6.{idx} {a['name']}", level=2)
        doc.add_paragraph(f"Definition: {a['definition']}")
        doc.add_paragraph(f"Working Principle: {a['working_principle']}")
        doc.add_paragraph(f"Construction: {a['construction']}")
        doc.add_paragraph(f"Radiation Pattern: {a['radiation_pattern']}")
        doc.add_paragraph("Key Equations: " + "  |  ".join(a["formulas"]))
        doc.add_paragraph("Design Parameters: " + "; ".join(a["design_parameters"]))
        doc.add_paragraph("Advantages: " + "; ".join(a["advantages"]))
        doc.add_paragraph("Disadvantages: " + "; ".join(a["disadvantages"]))
        doc.add_paragraph("Applications: " + ", ".join(a["applications"]))
        doc.add_paragraph("Design Procedure: " + " ".join(a["design_procedure"]))
        doc.add_paragraph(f"Practical Solved Example: {a['practical_example']}")

    # 7. Working Principles
    add_h1(f"7. Working Principle — {ctx['antenna_info']['name']}")
    doc.add_paragraph(ctx["antenna_info"]["working_principle"])
    doc.add_paragraph(f"Construction: {ctx['antenna_info']['construction']}")

    # 8. Complete Mathematical Formulas
    add_h1("8. Complete Mathematical Formulas (Categories 1–14)")
    for cat in FORMULA_CATEGORIES:
        doc.add_heading(cat["title"], level=2)
        tbl = doc.add_table(rows=1, cols=4)
        tbl.style = "Table Grid"
        tbl.rows[0].cells[0].text = "Formula"
        tbl.rows[0].cells[1].text = "Equation (LaTeX)"
        tbl.rows[0].cells[2].text = "Variables & Notes"
        tbl.rows[0].cells[3].text = "Units"
        for f in cat["formulas"]:
            rc = tbl.add_row().cells
            rc[0].text = f["name"]
            rc[1].text = f["latex"]
            rc[2].text = f["variables"]
            rc[3].text = f["units"]

    # 9. Formula Derivations
    add_h1("9. Formula Derivations & Physical Foundations")
    doc.add_paragraph(
        "Half-wave dipole directivity (1.643 = 2.15 dBi) derives from integrating U(theta) = (eta0 * I0^2 / (8*pi^2)) * "
        "[cos((pi/2)*cos(theta))/sin(theta)]^2 over 4*pi steradians. Quarter-wave monopole values (36.56 ohm, 5.17 dBi) follow "
        "by PEC ground image theory over the upper hemisphere. Microstrip patch dimensions account for fringing via Hammerstad's "
        "eps_reff and Delta_L corrections."
    )

    # 10. Antenna Design Calculations
    add_h1("10. Antenna Design Calculations & Solved Benchmarks")
    doc.add_heading(f"Primary Target Design: {ctx['antenna_info']['name']}", level=2)
    for step in ctx["design"]["formula_steps"]:
        doc.add_paragraph(step, style="List Bullet")

    benchmarks = [
        ("433 MHz Half-Wave Dipole", "half_wave_dipole", {"frequency": 433.0, "frequency_unit": "MHz"}),
        ("868 MHz Quarter-Wave Monopole", "quarter_wave_monopole", {"frequency": 868.0, "frequency_unit": "MHz"}),
        ("433 MHz 5-Element Yagi-Uda", "yagi_uda", {"frequency": 433.0, "frequency_unit": "MHz", "num_directors": 3}),
        ("2.45 GHz Microstrip Patch (Rogers RO4003C)", "microstrip_patch", {"frequency": 2450.0, "frequency_unit": "MHz", "er": 3.55, "substrate_thickness_mm": 0.813, "loss_tangent": 0.0027}),
        ("2.45 GHz 8-Turn Axial-Mode Helical", "helical", {"frequency": 2450.0, "frequency_unit": "MHz", "num_turns": 8}),
        ("5.8 GHz 1.2 m Parabolic Dish", "parabolic_dish", {"frequency": 5.8, "frequency_unit": "GHz", "dish_diameter_m": 1.2}),
    ]
    for b_label, b_id, b_params in benchmarks:
        b_res = calculate_antenna(b_id, b_params)
        doc.add_heading(f"Solved Benchmark: {b_label}", level=2)
        for st in b_res["formula_steps"]:
            doc.add_paragraph(st, style="List Bullet")

    # 11. Radiation Patterns
    add_h1("11. Radiation Patterns (Ideal Analytical)")
    doc.add_picture(io.BytesIO(ctx["polar_png"]), width=Inches(6.2))
    m = ctx["pattern"]["metrics"]
    doc.add_paragraph(
        f"Pattern Basis: {ctx['pattern']['pattern_basis']} | Main Lobe: {m['main_lobe_deg']} deg | "
        f"HPBW: {m['hpbw_deg']} deg | FNBW: {m['fnbw_deg']} deg | F/B: {m['front_to_back_db']} dB | SLL: {m['sidelobe_level_db']} dB."
    )

    # 12. Impedance Matching
    add_h1("12. Impedance Matching & VSWR Evaluation")
    mt = ctx["matching"]
    doc.add_paragraph(
        f"Z_L = {mt['z_load']['real_ohm']} + j{mt['z_load']['imag_ohm']} ohm vs Z0 = {mt['z0_ohm']} ohm -> "
        f"|Gamma| = {mt['reflection_coefficient']['magnitude']}, VSWR = {mt['vswr']}:1, "
        f"Return Loss = {mt['return_loss_db']} dB, Mismatch Loss = {mt['mismatch_loss_db']} dB, "
        f"Quarter-Wave Transformer Z_q = {mt['quarter_wave_transformer']['zq_ohm']} ohm."
    )

    # 13. RF Link Budget
    add_h1("13. RF Link Budget Analysis")
    for s in ctx["link"]["breakdown_steps"]:
        doc.add_paragraph(s, style="List Bullet")

    # 14. Simulation Methodology
    add_h1("14. Simulation Methodology (NEC-2 / openEMS)")
    doc.add_paragraph(
        "Analytical results establish initial geometry. Full-wave verification should be executed in NEC-2 (wire structures) "
        "or openEMS 3D FDTD (microstrip/aperture antennas) using the companion exported solver decks."
    )

    # 15. Results and Discussion
    add_h1("15. Results and Discussion")
    perf = ctx["design"]["performance"]
    doc.add_paragraph(
        f"IEEE Gain: {perf['gain_ieee_dbi']} dBi ({perf['gain_ieee_dbd']} dBd) | Realized Gain: {perf['gain_realized_dbi']} dBi | "
        f"Radiation Efficiency: {perf['radiation_efficiency_pct']}% | Total Efficiency: {perf['total_efficiency_pct']}% | "
        f"Link Viable: {ctx['link']['link_viable']} (Max LOS Range: {ctx['link']['max_los_range_km']} km)."
    )

    # 16. Applications
    add_h1("16. Applications")
    for app_item in ctx["antenna_info"]["applications"]:
        doc.add_paragraph(app_item, style="List Bullet")

    # 17. Advantages and Limitations
    add_h1("17. Advantages, Limitations & PCB Substrates")
    for adv in ctx["antenna_info"]["advantages"]:
        doc.add_paragraph(f"Advantage: {adv}", style="List Bullet")
    for dis in ctx["antenna_info"]["disadvantages"]:
        doc.add_paragraph(f"Limitation: {dis}", style="List Bullet")
    t_sub = doc.add_table(rows=1, cols=4)
    t_sub.style = "Table Grid"
    t_sub.rows[0].cells[0].text = "Substrate"
    t_sub.rows[0].cells[1].text = "Nominal er"
    t_sub.rows[0].cells[2].text = "tan(delta)"
    t_sub.rows[0].cells[3].text = "Use Case"
    for s in SUBSTRATE_MATERIALS:
        rc = t_sub.add_row().cells
        rc[0].text = s["name"]
        rc[1].text = str(s["er_nominal"])
        rc[2].text = str(s["loss_tangent"])
        rc[3].text = s["recommended_use"]

    # 18. ECE Learning Centre (Curriculum, Problems, MCQs, Viva, Labs)
    add_h1("18. ECE Learning Centre, Solved Numericals, MCQs & Viva Guide")
    for lvl in LEARNING_MODULE["levels"]:
        doc.add_heading(f"{lvl['level']} Track", level=2)
        doc.add_paragraph(lvl["summary"])
        for t in lvl["topics"]:
            doc.add_paragraph(t, style="List Bullet")
    doc.add_heading("Solved Engineering Numerical Problems", level=2)
    for np_item in LEARNING_MODULE["numerical_problems"]:
        doc.add_paragraph(f"[{np_item['level']}] {np_item['problem']}")
        doc.add_paragraph(f"Solution: {np_item['solution']}")
    doc.add_heading("Multiple-Choice Questions (with Answers)", level=2)
    for idx, q in enumerate(LEARNING_MODULE["mcqs"], start=1):
        doc.add_paragraph(f"{idx}. {q['question']}  (Answer: {q['options'][q['answer_index']]}) — {q['explanation']}")
    doc.add_heading("Viva Voce Questions & Answers", level=2)
    for v in LEARNING_MODULE["viva_questions"]:
        doc.add_paragraph(f"Q: {v['q']}  |  A: {v['a']}")
    doc.add_heading("Laboratory Experiments & Design Exercises", level=2)
    for lab in LEARNING_MODULE["lab_experiments"]:
        doc.add_paragraph(f"{lab['title']}: {lab['objective']}", style="List Bullet")
    for ex in LEARNING_MODULE["design_exercises"]:
        doc.add_paragraph(f"{ex['title']}: {ex['prompt']}", style="List Bullet")

    # 19. Conclusion
    add_h1("19. Conclusion")
    doc.add_paragraph(
        f"The analytical design for {ctx['antenna_info']['name']} at {ctx['design']['wave']['frequency_mhz']:.2f} MHz "
        "provides dimensionally verified starting dimensions, matching solutions, and link-budget margins ready for "
        "full-wave EM validation and VNA bench prototyping."
    )

    # 20. References
    add_h1("20. References")
    for ref in ctx["design"]["references"]:
        doc.add_paragraph(ref, style="List Bullet")

    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.getvalue()


def generate_pdf_report(report_req: dict[str, Any]) -> bytes:
    """Generate a complete 19-section PDF Engineering Report using ReportLab."""
    ctx = _prepare_report_context(report_req)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=44, rightMargin=44, topMargin=44, bottomMargin=44)
    styles = getSampleStyleSheet()
    h1_style = ParagraphStyle("NavyH1", parent=styles["Heading1"], textColor=colors.HexColor("#0d1b38"), spaceAfter=6)
    h2_style = ParagraphStyle("TealH2", parent=styles["Heading2"], textColor=colors.HexColor("#0f766e"), spaceAfter=4)
    body = styles["BodyText"]

    story: list[Any] = []
    # 1. Cover
    story.append(Spacer(1, 80))
    story.append(Paragraph("<b>ANTENNALAB PRO — ENGINEERING REPORT</b>", ParagraphStyle("Cov", fontSize=20, textColor=colors.HexColor("#0d1b38"), alignment=1)))
    story.append(Spacer(1, 18))
    story.append(Paragraph(f"<b>{ctx['title']}</b>", ParagraphStyle("Sub", fontSize=14, textColor=colors.HexColor("#0d9488"), alignment=1)))
    story.append(Spacer(1, 24))
    story.append(Paragraph(
        f"Target Antenna: {ctx['antenna_info']['name']}<br/>"
        f"Frequency: {ctx['design']['wave']['frequency_mhz']:.3f} MHz (lambda = {ctx['design']['wave']['wavelength_mm']:.2f} mm)<br/>"
        f"Author: {ctx['author']} | Generated: {ctx['generated_utc']}",
        ParagraphStyle("Meta", fontSize=10.5, alignment=1),
    ))
    story.append(PageBreak())

    sections = [
        ("2. Abstract", f"Analytical RF engineering report for {ctx['antenna_info']['name']} at {ctx['design']['wave']['frequency_mhz']:.3f} MHz covering EM theory, sizing, pattern analysis, matching, and Friis link budget."),
        ("3. Introduction to Antenna Engineering", "Antennas couple guided waves to free-space waves via oscillating currents or aperture fields, characterized by Z_in, VSWR, radiation efficiency, directivity, gain (dBi/dBd), and polarization."),
        ("4. Antenna Classification", "Comprehensive taxonomy spanning 10 Omnidirectional topologies and 10 Directional topologies."),
        ("5. Omnidirectional Antennas", ", ".join(a["name"] for a in OMNIDIRECTIONAL_ANTENNAS) + "."),
        ("6. Directional Antennas", ", ".join(a["name"] for a in DIRECTIONAL_ANTENNAS) + "."),
        (f"7. Working Principle — {ctx['antenna_info']['name']}", f"{ctx['antenna_info']['working_principle']} Construction: {ctx['antenna_info']['construction']}"),
    ]
    for title, text in sections:
        story.append(Paragraph(title, h1_style))
        story.append(Paragraph(text, body))
        story.append(Spacer(1, 6))

    story.append(Paragraph("8. Complete Mathematical Formulas (Summary Across 14 Categories)", h1_style))
    f_rows = [["Category", "Key Formula", "Equation"]]
    for cat in FORMULA_CATEGORIES:
        first_f = cat["formulas"][0]
        f_rows.append([cat["title"].split(": ")[-1], first_f["name"], first_f["latex"][:64]])
    ft = Table(f_rows, colWidths=[145, 145, 210])
    ft.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d1b38")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
    ]))
    story.append(ft)
    story.append(Spacer(1, 10))

    story.append(Paragraph("9. Formula Derivations", h1_style))
    story.append(Paragraph("Dipole radiation resistance and patch slot conductance G1/G12 are integrated numerically via SciPy; monopole impedance derives via PEC image theory; Friis path loss derives from spherical power density S = P_t*G_t/(4*pi*d^2).", body))

    story.append(Paragraph("10. Antenna Design Calculations", h1_style))
    for s in ctx["design"]["formula_steps"]:
        story.append(Paragraph(f"• {s}", body))

    story.append(Paragraph("11. Radiation Patterns (Ideal Analytical)", h1_style))
    story.append(RLImage(io.BytesIO(ctx["polar_png"]), width=470, height=206))
    m = ctx["pattern"]["metrics"]
    story.append(Paragraph(f"Main Lobe: {m['main_lobe_deg']} deg | HPBW: {m['hpbw_deg']} deg | F/B: {m['front_to_back_db']} dB | SLL: {m['sidelobe_level_db']} dB", body))

    mt = ctx["matching"]
    story.append(Paragraph("12. Impedance Matching", h1_style))
    story.append(Paragraph(f"Z_L = {mt['z_load']['real_ohm']} + j{mt['z_load']['imag_ohm']} ohm, VSWR = {mt['vswr']}:1, Return Loss = {mt['return_loss_db']} dB, QWT Z_q = {mt['quarter_wave_transformer']['zq_ohm']} ohm.", body))

    story.append(Paragraph("13. RF Link Budget", h1_style))
    for s in ctx["link"]["breakdown_steps"]:
        story.append(Paragraph(f"• {s}", body))

    story.append(Paragraph("14. Simulation Methodology", h1_style))
    story.append(Paragraph("Analytical synthesis is paired with NEC-2 wire decks and openEMS 3D FDTD starter scripts for full-wave validation.", body))

    perf = ctx["design"]["performance"]
    story.append(Paragraph("15. Results and Discussion", h1_style))
    story.append(Paragraph(f"IEEE Gain = {perf['gain_ieee_dbi']} dBi ({perf['gain_ieee_dbd']} dBd), Radiation Efficiency = {perf['radiation_efficiency_pct']}%, Max LOS Range = {ctx['link']['max_los_range_km']} km.", body))

    story.append(Paragraph("16. Applications", h1_style))
    story.append(Paragraph(", ".join(ctx["antenna_info"]["applications"]), body))

    story.append(Paragraph("17. Advantages and Limitations", h1_style))
    story.append(Paragraph("Advantages: " + "; ".join(ctx["antenna_info"]["advantages"]) + ". Limitations: " + "; ".join(ctx["antenna_info"]["disadvantages"]), body))

    story.append(Paragraph("18. Conclusion", h1_style))
    story.append(Paragraph("Closed-form and numerical sizing complete; ready for full-wave EM verification and VNA bench characterization.", body))

    story.append(Paragraph("19. References", h1_style))
    for r in ctx["design"]["references"]:
        story.append(Paragraph(f"• {r}", body))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
