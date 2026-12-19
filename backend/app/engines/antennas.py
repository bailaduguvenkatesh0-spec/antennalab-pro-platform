"""Complete physics-based & empirical design calculators for all 20 antenna types."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import integrate

from app.core.constants import (
    C0,
    ETA0,
    db_from_linear,
    dbi_to_dbd,
    length_conversions,
    require_positive,
    require_range,
    to_hz,
    wave_fundamentals,
)


def _wire_radiation_resistance_dipole(length_m: float, lam_m: float) -> float:
    """
    Compute radiation resistance R_r referenced to current maximum for a center-fed
    thin wire dipole of total length L using numerical integration (Balanis Eq. 4-62/4-68).
    """
    kl_half = math.pi * (length_m / lam_m)

    def integrand(theta: float) -> float:
        s = math.sin(theta)
        if abs(s) < 1.0e-9:
            return 0.0
        num = math.cos(kl_half * math.cos(theta)) - math.cos(kl_half)
        return (num * num) / s

    integral_val, _ = integrate.quad(integrand, 0.0, math.pi, epsabs=1e-9, epsrel=1e-9)
    return (ETA0 / (2.0 * math.pi)) * integral_val


def _wire_directivity_dipole(length_m: float, lam_m: float) -> float:
    """Compute exact numerical directivity of a thin center-fed dipole of length L."""
    kl_half = math.pi * (length_m / lam_m)

    def pattern_sq(theta: float) -> float:
        s = math.sin(theta)
        if abs(s) < 1.0e-9:
            return 0.0
        num = math.cos(kl_half * math.cos(theta)) - math.cos(kl_half)
        return (num / s) ** 2

    thetas = np.linspace(1e-5, math.pi - 1e-5, 1801)
    vals = np.array([pattern_sq(float(t)) for t in thetas])
    max_val = float(np.max(vals))
    prad_norm, _ = integrate.quad(lambda th: pattern_sq(th) * math.sin(th), 0.0, math.pi, epsabs=1e-8)
    if prad_norm <= 0.0:
        return 1.5
    return (2.0 * max_val) / prad_norm


def _dipole_end_effect_factor(lam_m: float, wire_dia_mm: float) -> float:
    """
    Empirical end-effect shortening factor K (~0.94..0.98) as a function of L/d ratio
    (ARRL / Balanis thin-wire correction).
    """
    dia_m = wire_dia_mm / 1000.0
    if dia_m <= 0.0:
        return 0.95
    ratio = (0.5 * lam_m) / dia_m
    ratio = max(10.0, min(ratio, 1.0e6))
    # Empirical fit matching standard K=0.95..0.98 across L/d = 50..10000
    k = 1.0 - 0.11 / math.log10(ratio + 10.0)
    return max(0.92, min(0.985, k))


def _efficiency_metrics(r_rad: float, r_loss: float, directivity_lin: float, z_in: complex, z0: float) -> dict[str, Any]:
    r_loss = max(0.0, r_loss)
    e_cd = r_rad / (r_rad + r_loss) if (r_rad + r_loss) > 0.0 else 0.0
    gamma = (z_in - z0) / (z_in + z0) if abs(z_in + z0) > 0.0 else 1.0 + 0j
    mag_g = min(0.999999, abs(gamma))
    e_r = 1.0 - mag_g * mag_g
    e_tot = e_cd * e_r
    vswr = (1.0 + mag_g) / (1.0 - mag_g)
    dir_dbi = db_from_linear(directivity_lin)
    gain_ieee_lin = e_cd * directivity_lin
    gain_ieee_dbi = db_from_linear(gain_ieee_lin)
    gain_real_dbi = db_from_linear(e_tot * directivity_lin)
    return {
        "directivity_linear": round(directivity_lin, 4),
        "directivity_dbi": round(dir_dbi, 3),
        "directivity_dbd": round(dbi_to_dbd(dir_dbi), 3),
        "gain_ieee_linear": round(gain_ieee_lin, 4),
        "gain_ieee_dbi": round(gain_ieee_dbi, 3),
        "gain_ieee_dbd": round(dbi_to_dbd(gain_ieee_dbi), 3),
        "gain_realized_dbi": round(gain_real_dbi, 3),
        "radiation_efficiency_pct": round(e_cd * 100.0, 2),
        "mismatch_efficiency_pct": round(e_r * 100.0, 2),
        "total_efficiency_pct": round(e_tot * 100.0, 2),
        "vswr": round(vswr, 3),
        "return_loss_db": round(-20.0 * math.log10(max(1e-6, mag_g)), 2),
        "impedance_real_ohm": round(z_in.real, 3),
        "impedance_imag_ohm": round(z_in.imag, 3),
    }


def _copper_loss_resistance(length_m: float, wire_dia_mm: float, freq_hz: float, conductivity: float = 5.8e7) -> float:
    """High-frequency skin-effect conductor ohmic loss resistance for a uniform wire."""
    if wire_dia_mm <= 0.0:
        return 0.0
    mu0 = 4.0e-7 * math.pi
    radius_m = (wire_dia_mm / 1000.0) / 2.0
    rs = math.sqrt((math.pi * freq_hz * mu0) / conductivity)
    # Factor 0.5 accounts for sinusoidal current distribution integral along resonant wire
    return 0.5 * (length_m / (2.0 * math.pi * radius_m)) * rs


def _calculate_patch_rectangular(lam_m: float, freq_hz: float, er: float, h_mm: float, tan_d: float, z0: float) -> dict[str, Any]:
    """Rectangular microstrip patch using Balanis / Hammerstad transmission-line model + SciPy G1/G12."""
    h_m = require_positive("substrate_thickness_mm", h_mm) / 1000.0
    require_range("relative_permittivity", er, 1.0, 30.0)
    require_range("loss_tangent", tan_d, 0.0, 0.2)

    w_m = (C0 / (2.0 * freq_hz)) * math.sqrt(2.0 / (er + 1.0))
    eps_reff = ((er + 1.0) / 2.0) + ((er - 1.0) / 2.0) * (1.0 / math.sqrt(1.0 + 12.0 * (h_m / w_m)))

    num = (eps_reff + 0.3) * (w_m / h_m + 0.264)
    den = (eps_reff - 0.258) * (w_m / h_m + 0.8)
    delta_l_m = 0.412 * h_m * (num / den)

    l_eff_m = C0 / (2.0 * freq_hz * math.sqrt(eps_reff))
    l_m = l_eff_m - 2.0 * delta_l_m

    k0 = 2.0 * math.pi / lam_m
    x = k0 * w_m

    # Balanis Eq. 14-12a/b numerical slot conductance G1 and mutual conductance G12
    def g1_integrand(th: float) -> float:
        s = math.sin(th)
        if abs(s) < 1e-9:
            return 0.0
        arg = (x / 2.0) * math.cos(th)
        sinc_val = 1.0 if abs(arg) < 1e-9 else (math.sin(arg) / arg)
        return (sinc_val * (x / 2.0) * s) ** 2 * s

    i1, _ = integrate.quad(g1_integrand, 0.0, math.pi, epsabs=1e-9)
    g1 = i1 / (120.0 * math.pi * math.pi)

    from scipy.special import j0

    def g12_integrand(th: float) -> float:
        s = math.sin(th)
        if abs(s) < 1e-9:
            return 0.0
        arg = (x / 2.0) * math.cos(th)
        sinc_val = 1.0 if abs(arg) < 1e-9 else (math.sin(arg) / arg)
        return (sinc_val * (x / 2.0) * s) ** 2 * j0(k0 * l_m * s) * s

    i12, _ = integrate.quad(g12_integrand, 0.0, math.pi, epsabs=1e-9)
    g12 = i12 / (120.0 * math.pi * math.pi)

    r_in_edge = 1.0 / (2.0 * max(1e-6, g1 + g12))
    ratio = min(1.0, max(0.0, z0 / r_in_edge))
    y0_m = (l_m / math.pi) * math.acos(math.sqrt(ratio))

    # Standard cavity Q terms (Balanis Sec. 14.2.5)
    q_d = 1.0 / tan_d if tan_d > 0.0 else 1.0e6
    q_c = h_m * math.sqrt(math.pi * freq_hz * 4.0e-7 * math.pi * 5.8e7)
    # Radiation Q from total parallel slot conductance 2*(G1+G12)
    z_patch_approx = (ETA0 / math.sqrt(eps_reff)) * (h_m / w_m)
    q_r = (math.pi / 4.0) * (1.0 / max(1e-6, (g1 + g12) * z_patch_approx))
    inv_qt = (1.0 / q_r) + (1.0 / q_d) + (1.0 / q_c)
    q_t = 1.0 / inv_qt
    e_cd = q_t / q_r
    fbw_vswr2 = 1.0 / (math.sqrt(2.0) * q_t)  # (VSWR - 1) / (Q_t * sqrt(VSWR)) for VSWR=2

    # Directivity D_2 from Balanis Eq. 14-53 (two radiating slots in phase)
    dir_lin = (2.0 * (2.0 * math.pi * w_m / lam_m) ** 2) / max(1e-9, i1 + i12)

    # Hammerstad microstrip line width for target impedance Z0 (used for KiCad/PCB synthesis)
    a_h = (z0 / 60.0) * math.sqrt((er + 1.0) / 2.0) + ((er - 1.0) / (er + 1.0)) * (0.23 + 0.11 / er)
    b_h = (377.0 * math.pi) / (2.0 * z0 * math.sqrt(er))
    w_over_h = (8.0 * math.exp(a_h)) / max(1e-6, math.exp(2.0 * a_h) - 2.0)
    if w_over_h > 2.0:
        w_over_h = (2.0 / math.pi) * (
            b_h - 1.0 - math.log(2.0 * b_h - 1.0)
            + ((er - 1.0) / (2.0 * er)) * (math.log(b_h - 1.0) + 0.39 - 0.61 / er)
        )
    w_feed_m = w_over_h * h_m

    lg_min_m = l_m + 6.0 * h_m
    wg_min_m = w_m + 6.0 * h_m

    z_matched = complex(r_in_edge * (math.cos(math.pi * y0_m / l_m) ** 2), 0.0)
    perf = _efficiency_metrics(r_in_edge, r_in_edge * ((1.0 / max(1e-4, e_cd)) - 1.0), dir_lin, z_matched, z0)
    perf["edge_input_impedance_ohm"] = round(r_in_edge, 2)
    perf["matched_inset_impedance_ohm"] = round(z_matched.real, 2)
    perf["q_total"] = round(q_t, 2)
    perf["q_rad"] = round(q_r, 2)
    perf["fractional_bandwidth_pct"] = round(fbw_vswr2 * 100.0, 2)
    perf["bandwidth_mhz"] = round((fbw_vswr2 * freq_hz) / 1.0e6, 3)
    perf["feedline_50ohm_width_mm"] = round(w_feed_m * 1000.0, 3)

    return {
        "patch_shape": "rectangular",
        "dimensions": {
            "patch_width_W": length_conversions(w_m),
            "patch_length_L": length_conversions(l_m),
            "effective_length_Leff": length_conversions(l_eff_m),
            "fringing_extension_dL": length_conversions(delta_l_m),
            "inset_feed_y0": length_conversions(y0_m),
            "feedline_width_w0": length_conversions(w_feed_m),
            "min_ground_length_Lg": length_conversions(lg_min_m),
            "min_ground_width_Wg": length_conversions(wg_min_m),
        },
        "substrate": {
            "er": er,
            "eps_reff": round(eps_reff, 4),
            "thickness_mm": h_mm,
            "loss_tangent": tan_d,
        },
        "performance": perf,
        "formula_steps": [
            f"W = c / (2*f*sqrt((er+1)/2)) = {w_m*1000:.3f} mm",
            f"eps_reff = (er+1)/2 + (er-1)/2 * (1 + 12*h/W)^(-0.5) = {eps_reff:.4f}",
            f"Delta_L = 0.412*h * ((eps_reff+0.3)(W/h+0.264))/((eps_reff-0.258)(W/h+0.8)) = {delta_l_m*1000:.3f} mm",
            f"L_eff = c / (2*f*sqrt(eps_reff)) = {l_eff_m*1000:.3f} mm",
            f"L = L_eff - 2*Delta_L = {l_m*1000:.3f} mm",
            f"G1 = {g1:.6f} S, G12 = {g12:.6f} S (SciPy numerical integration) => R_in(edge) = {r_in_edge:.2f} ohm",
            f"Inset feed y0 = (L/pi)*acos(sqrt(Z0/R_in_edge)) = {y0_m*1000:.3f} mm",
            f"Q_total = {q_t:.2f}, VSWR<2 BW = {fbw_vswr2*100:.2f}% ({(fbw_vswr2*freq_hz)/1e6:.2f} MHz)",
        ],
    }


def _calculate_patch_circular(lam_m: float, freq_hz: float, er: float, h_mm: float, tan_d: float, z0: float) -> dict[str, Any]:
    """Circular microstrip patch (TM_110 dominant mode, chi'_11 = 1.84118) per Balanis Eq. 14-69."""
    h_m = require_positive("substrate_thickness_mm", h_mm) / 1000.0
    h_cm = h_m * 100.0
    f_ghz = freq_hz / 1.0e9
    f_big = 8.791 / (f_ghz * math.sqrt(er))
    # Solve a_eff = a * sqrt(1 + (2*h/(pi*a*er))*(ln(pi*a/(2*h)) + 1.7726)) iteratively
    a_cm = f_big / math.sqrt(1.0 + (2.0 * h_cm / (math.pi * er * f_big)) * (math.log(math.pi * f_big / (2.0 * h_cm)) + 1.7726))
    a_m = a_cm / 100.0
    a_eff_m = a_m * math.sqrt(1.0 + (2.0 * h_m / (math.pi * a_m * er)) * (math.log(math.pi * a_m / (2.0 * h_m)) + 1.7726))
    # Cavity model efficiency / BW approximation
    q_d = 1.0 / tan_d if tan_d > 0.0 else 1.0e6
    q_c = h_m * math.sqrt(math.pi * freq_hz * 4.0e-7 * math.pi * 5.8e7)
    q_r = 25.0 * (er / 2.2) * (0.005 / max(1e-4, h_m / lam_m))
    q_t = 1.0 / ((1.0 / q_r) + (1.0 / q_d) + (1.0 / q_c))
    e_cd = q_t / q_r
    fbw = 1.0 / (math.sqrt(2.0) * q_t)
    dir_lin = 4.6  # ~6.6 dBi nominal TM110 circular patch
    perf = _efficiency_metrics(z0, z0 * ((1.0 / max(1e-4, e_cd)) - 1.0), dir_lin, complex(z0, 0.0), z0)
    perf["fractional_bandwidth_pct"] = round(fbw * 100.0, 2)
    perf["bandwidth_mhz"] = round((fbw * freq_hz) / 1.0e6, 3)

    return {
        "patch_shape": "circular",
        "dimensions": {
            "physical_radius_a": length_conversions(a_m),
            "physical_diameter_2a": length_conversions(2.0 * a_m),
            "effective_radius_aeff": length_conversions(a_eff_m),
            "min_ground_diameter": length_conversions(2.0 * a_m + 6.0 * h_m),
        },
        "substrate": {"er": er, "thickness_mm": h_mm, "loss_tangent": tan_d},
        "performance": perf,
        "formula_steps": [
            f"F = 8.791 / (f_GHz * sqrt(er)) = {f_big:.4f} cm",
            f"Physical radius a = F / sqrt(1 + (2h/(pi*er*F))*(ln(pi*F/(2h))+1.7726)) = {a_m*1000:.3f} mm",
            f"Effective fringing radius a_eff = {a_eff_m*1000:.3f} mm (TM110 mode, chi'_11 = 1.8412)",
            f"Estimated Q_total = {q_t:.2f}, VSWR<2 BW = {fbw*100:.2f}%",
        ],
    }


def calculate_antenna(antenna_type: str, params: dict[str, Any]) -> dict[str, Any]:
    """Unified dispatcher for all 20 omnidirectional and directional antenna designs."""
    freq_val = float(params.get("frequency", 2400.0))
    freq_unit = str(params.get("frequency_unit", "MHz"))
    freq_hz = to_hz(freq_val, freq_unit)
    wave = wave_fundamentals(freq_hz)
    lam = wave["wavelength_m"]
    z0 = require_positive("z0_ohm", float(params.get("z0_ohm", 50.0)))
    wire_dia_mm = float(params.get("wire_diameter_mm", 2.0))
    conductivity = float(params.get("conductivity_s_m", 5.8e7))

    t = antenna_type.lower().strip()
    assumptions: list[str] = [
        "Free-space environment without nearby conductive obstructions unless ground plane is modeled.",
        "Analytical/empirical closed-form equations; verify final tuning with NEC-2 or openEMS full-wave solver.",
    ]
    references: list[str] = [
        "C. A. Balanis, Antenna Theory: Analysis and Design, 4th Ed., Wiley.",
        "W. L. Stutzman & G. A. Thiele, Antenna Theory and Design, 3rd Ed., Wiley.",
    ]

    if t in ("dipole", "half_wave_dipole"):
        k_factor = _dipole_end_effect_factor(lam, wire_dia_mm)
        l_ideal = 0.5 * lam
        l_prac = k_factor * l_ideal
        r_rad = _wire_radiation_resistance_dipole(l_ideal, lam)
        r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity)
        dir_lin = _wire_directivity_dipole(l_ideal, lam)
        # At exact 0.5*lam Z_in = 73.13 + j42.5; evaluate practical R_rad directly at L_prac
        r_rad_prac = _wire_radiation_resistance_dipole(l_prac, lam)
        z_ideal = complex(r_rad, 42.5)
        z_prac = complex(r_rad_prac, 0.0)
        perf = _efficiency_metrics(z_prac.real, r_loss, dir_lin, z_prac, z0)
        return {
            "antenna_type": t,
            "category": "omnidirectional",
            "wave": wave,
            "dimensions": {
                "ideal_total_length": length_conversions(l_ideal),
                "practical_total_length": length_conversions(l_prac),
                "practical_arm_length": length_conversions(0.5 * l_prac),
                "end_effect_factor_K": round(k_factor, 4),
            },
            "performance": perf,
            "ideal_vs_practical": {
                "ideal_impedance_ohm": f"{z_ideal.real:.2f} + j{z_ideal.imag:.2f}",
                "practical_resonant_impedance_ohm": f"{z_prac.real:.2f} + j0.00",
                "ideal_length_mm": round(l_ideal * 1000.0, 2),
                "practical_length_mm": round(l_prac * 1000.0, 2),
            },
            "formula_steps": [
                f"lambda = c0 / f = {lam*1000:.3f} mm",
                f"L_ideal = lambda / 2 = {l_ideal*1000:.3f} mm",
                f"End-effect factor K (L/d = {(l_ideal/(wire_dia_mm/1000)):.1f}) = {k_factor:.4f}",
                f"L_practical = K * lambda / 2 = {l_prac*1000:.3f} mm (each arm = {0.5*l_prac*1000:.3f} mm)",
                f"Numerical R_rad (SciPy) = {r_rad:.2f} ohm, R_loss (skin effect) = {r_loss:.4f} ohm",
                f"Directivity D = {dir_lin:.3f} ({db_from_linear(dir_lin):.2f} dBi / {dbi_to_dbd(db_from_linear(dir_lin)):.2f} dBd)",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t in ("quarter_wave_monopole", "monopole", "ground_plane", "whip", "sleeve_dipole", "vertical"):
        if t == "sleeve_dipole":
            l_ideal = 0.5 * lam
            k_factor = _dipole_end_effect_factor(lam, wire_dia_mm)
            l_prac = k_factor * l_ideal
            sleeve_len = 0.25 * lam
            r_rad = 73.13
            r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity)
            dir_lin = 1.643
            z_in = complex(r_rad * 0.95, 0.0)
            dims = {
                "upper_radiator_length": length_conversions(0.5 * l_prac),
                "quarter_wave_sleeve_length": length_conversions(sleeve_len),
                "total_length": length_conversions(l_prac),
            }
            steps = [
                f"Upper radiator ~ lambda/4 * K = {0.5*l_prac*1000:.2f} mm",
                f"Coaxial balun sleeve skirt = lambda/4 = {sleeve_len*1000:.2f} mm",
            ]
        elif t == "whip":
            whip_mode = str(params.get("whip_mode", "quarter_wave"))
            if whip_mode == "five_eighths":
                l_ideal = 0.625 * lam
                l_prac = 0.97 * l_ideal
                dir_lin = 3.25  # ~5.12 dBi (~3 dBd) over ground plane
                r_rad = 50.0  # Base coil matched to 50 ohm
                r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity) + 1.5
            else:
                l_ideal = 0.25 * lam
                l_prac = _dipole_end_effect_factor(lam, wire_dia_mm) * l_ideal
                dir_lin = 3.286
                r_rad = 36.56
                r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity) + 0.5
            z_in = complex(r_rad, 0.0)
            dims = {
                "whip_length_ideal": length_conversions(l_ideal),
                "whip_length_practical": length_conversions(l_prac),
                "min_ground_plane_radius": length_conversions(0.25 * lam),
            }
            steps = [
                f"lambda = c0 / f = {lam*1000:.2f} mm; Whip mode={whip_mode}",
                f"L_ideal = {l_ideal*1000:.2f} mm -> L_practical = {l_prac*1000:.2f} mm",
                f"R_rad ~ {r_rad:.2f} ohm, min counterpoise radius = lambda/4 = {0.25*lam*1000:.2f} mm",
            ]
        elif t == "ground_plane":
            l_ideal = 0.25 * lam
            k_factor = _dipole_end_effect_factor(lam, wire_dia_mm)
            l_prac = k_factor * l_ideal
            radial_len = 1.05 * l_ideal
            # 45 deg drooping radials raise R_in from 36.5 ohm toward ~50 ohm
            r_rad = 48.0
            r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity)
            dir_lin = 3.10
            z_in = complex(r_rad, 0.0)
            dims = {
                "vertical_radiator_length": length_conversions(l_prac),
                "radial_length_4x_45deg": length_conversions(radial_len),
                "radial_droop_deg": 45.0,
            }
            steps = [
                f"Vertical element = K * lambda/4 = {l_prac*1000:.2f} mm",
                f"4x drooping radials (45 deg) = 1.05 * lambda/4 = {radial_len*1000:.2f} mm (raises Z_in toward ~50 ohm)",
            ]
        elif t == "vertical":
            elec_len = require_range("electrical_length_lambda", float(params.get("electrical_length_lambda", 0.25)), 0.05, 0.75)
            l_ideal = elec_len * lam
            l_prac = 0.96 * l_ideal
            r_rad = 0.5 * _wire_radiation_resistance_dipole(2.0 * l_ideal, lam)
            r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity) + 2.0  # ground loss
            dir_lin = 2.0 * _wire_directivity_dipole(2.0 * l_ideal, lam)
            z_in = complex(r_rad, 0.0)
            dims = {
                "vertical_height": length_conversions(l_prac),
                "recommended_radial_length": length_conversions(0.25 * lam),
            }
            steps = [
                f"Vertical electrical length = {elec_len:.3f} lambda => L = {l_prac*1000:.2f} mm",
                f"Image theory R_rad = 0.5 * R_dipole(2L) = {r_rad:.2f} ohm (+2 ohm ground loss)",
            ]
        else:
            # quarter_wave_monopole / monopole
            l_ideal = 0.25 * lam
            k_factor = _dipole_end_effect_factor(lam, wire_dia_mm)
            l_prac = k_factor * l_ideal
            r_rad = 36.56
            r_loss = _copper_loss_resistance(l_prac, wire_dia_mm, freq_hz, conductivity)
            dir_lin = 3.286  # 5.17 dBi over infinite PEC ground
            z_in = complex(r_rad, 0.0)
            dims = {
                "ideal_quarter_wave_length": length_conversions(l_ideal),
                "practical_monopole_length": length_conversions(l_prac),
                "min_ground_plane_radius": length_conversions(0.25 * lam),
            }
            steps = [
                f"L_ideal = lambda / 4 = {l_ideal*1000:.3f} mm",
                f"L_practical = K * lambda / 4 = {l_prac*1000:.3f} mm",
                "Infinite PEC ground image theory: R_rad = 36.56 ohm, D = 3.286 (5.17 dBi)",
            ]
            assumptions.append("Directivity 5.17 dBi assumes infinite PEC ground plane; finite ground lowers max gain angle upward.")

        perf = _efficiency_metrics(r_rad, r_loss, dir_lin, z_in, z0)
        return {
            "antenna_type": t,
            "category": "omnidirectional",
            "wave": wave,
            "dimensions": dims,
            "performance": perf,
            "formula_steps": steps,
            "assumptions": assumptions,
            "references": references,
        }

    if t == "rubber_duck":
        # Normal-mode helical monopole (electrically small D << lambda, L ~ 0.12*lambda)
        elec_len = require_range("physical_length_lambda", float(params.get("physical_length_lambda", 0.12)), 0.05, 0.25)
        l_phys = elec_len * lam
        helix_dia = 0.02 * lam
        r_rad = 1579.1367 * (elec_len ** 2)  # Small-monopole R_r ~ 160*pi^2*(L/lam)^2
        r_loss = 8.0  # Typical coil + rubber jacket + handheld ground loss (empirical)
        dir_lin = 1.5  # Short monopole ~ 1.76 dBi (handheld body shifts pattern)
        z_in = complex(r_rad + r_loss, 0.0)
        perf = _efficiency_metrics(r_rad, r_loss, dir_lin, z_in, z0)
        assumptions.append("Empirical normal-mode helical approximation (R_loss ~ 8 ohm assumed for compact coil & handheld ground).")
        return {
            "antenna_type": t,
            "category": "omnidirectional",
            "wave": wave,
            "dimensions": {
                "physical_height": length_conversions(l_phys),
                "coil_diameter": length_conversions(helix_dia),
                "wire_unwound_approx": length_conversions(0.25 * lam),
            },
            "performance": perf,
            "formula_steps": [
                f"Shortened physical length L = {elec_len:.2f}*lambda = {l_phys*1000:.2f} mm",
                f"Small-monopole radiation resistance R_r ~ 160*pi^2*(L/lambda)^2 = {r_rad:.2f} ohm",
                f"With empirical coil/body loss R_loss = {r_loss:.1f} ohm => Radiation eff = {perf['radiation_efficiency_pct']:.1f}%",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "collinear":
        n_elem = int(require_range("num_elements", float(params.get("num_elements", 4)), 2, 16))
        elem_len = 0.475 * lam
        spacing = 0.5 * lam
        total_h = n_elem * elem_len + (n_elem - 1) * (0.1 * lam)
        dir_lin = 1.643 * n_elem * 0.88  # Practical phasing taper efficiency
        r_rad = 50.0
        r_loss = 1.2 * n_elem
        perf = _efficiency_metrics(r_rad, r_loss, dir_lin, complex(50.0, 0.0), z0)
        hpbw_el = 50.8 / max(1.0, total_h / lam)
        perf["elevation_hpbw_deg"] = round(hpbw_el, 2)
        return {
            "antenna_type": t,
            "category": "omnidirectional",
            "wave": wave,
            "dimensions": {
                "element_length": length_conversions(elem_len),
                "element_spacing": length_conversions(spacing),
                "total_array_height": length_conversions(total_h),
                "num_elements": n_elem,
            },
            "performance": perf,
            "formula_steps": [
                f"Stacked N={n_elem} half-wave elements (~0.475*lambda = {elem_len*1000:.2f} mm each)",
                f"Total vertical aperture = {total_h:.3f} m => Elevation HPBW ~ 50.8/(L/lambda) = {hpbw_el:.1f} deg",
                f"Estimated gain = {perf['gain_ieee_dbi']:.2f} dBi ({perf['gain_ieee_dbd']:.2f} dBd)",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "discone":
        # Input frequency treated as lowest operating frequency f_min
        l_cone = 0.25 * lam
        d_disc = 0.7 * l_cone
        d_cone_base = l_cone  # 60 deg flare (30 deg half-angle) => base dia = L_cone
        f_max_hz = freq_hz * 10.0
        perf = _efficiency_metrics(50.0, 1.0, 1.64, complex(50.0, 0.0), z0)
        perf["usable_bandwidth_range_mhz"] = f"{freq_hz/1e6:.1f} - {f_max_hz/1e6:.1f} MHz (10:1 nominal)"
        return {
            "antenna_type": t,
            "category": "omnidirectional",
            "wave": wave,
            "dimensions": {
                "cone_slant_length": length_conversions(l_cone),
                "cone_base_diameter": length_conversions(d_cone_base),
                "top_disc_diameter": length_conversions(d_disc),
                "cone_flare_angle_deg": 60.0,
            },
            "performance": perf,
            "formula_steps": [
                f"At f_min = {freq_hz/1e6:.2f} MHz (lambda_max = {lam*1000:.1f} mm):",
                f"Cone slant length L_cone = 0.25 * lambda_max = {l_cone*1000:.2f} mm",
                f"Top disc diameter D_disc = 0.7 * L_cone = {d_disc*1000:.2f} mm",
                "Cone flare angle = 60 deg (half-angle 30 deg) provides wideband ~50 ohm match across ~10:1 ratio",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "yagi_uda":
        n_dir = int(require_range("num_directors", float(params.get("num_directors", 3)), 1, 20))
        l_refl = 0.495 * lam
        l_driven = 0.473 * lam
        # Empirical NBS/Viezbicke director taper
        dir_lengths = [(0.455 - 0.004 * min(i, 6)) * lam for i in range(n_dir)]
        s_refl = 0.20 * lam
        s_dir = 0.25 * lam
        boom_len = s_refl + n_dir * s_dir
        # Empirical Yagi gain estimate (Kraus/NBS boom-length model: G ~ 1.66 * (boom/lam) + 2.15 or 10*log10(4.5 + 7*boom/lam))
        boom_lam = boom_len / lam
        dir_lin = 3.2 + 6.8 * boom_lam
        z_in = complex(24.0, 0.0) if n_dir >= 2 else complex(38.0, 0.0)  # Typical un-matched driven element impedance
        r_loss = _copper_loss_resistance(l_driven, wire_dia_mm, freq_hz, conductivity) * (n_dir + 2)
        perf = _efficiency_metrics(z_in.real, r_loss, dir_lin, z_in, z0)
        perf["front_to_back_est_db"] = round(min(22.0, 11.0 + 2.2 * n_dir), 1)
        perf["gamma_match_note"] = "Driven impedance ~24 ohm requires gamma match or folded dipole (4:1 balun) for 50 ohm feed."
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "reflector_length": length_conversions(l_refl),
                "driven_element_length": length_conversions(l_driven),
                "director_1_length": length_conversions(dir_lengths[0]),
                "director_last_length": length_conversions(dir_lengths[-1]),
                "reflector_spacing": length_conversions(s_refl),
                "director_spacing": length_conversions(s_dir),
                "total_boom_length": length_conversions(boom_len),
                "total_elements": n_dir + 2,
            },
            "performance": perf,
            "starting_vs_optimized_note": "Dimensions are empirical NBS starting values; final director lengths & boom spacings should be optimized via NEC-2 Method of Moments.",
            "formula_steps": [
                f"Reflector = 0.495 * lambda = {l_refl*1000:.2f} mm (spacing 0.20*lambda = {s_refl*1000:.2f} mm)",
                f"Driven = 0.473 * lambda = {l_driven*1000:.2f} mm",
                f"Directors ({n_dir}x, tapered 0.455..0.431*lambda) = {dir_lengths[0]*1000:.2f} .. {dir_lengths[-1]*1000:.2f} mm",
                f"Total boom = {boom_len*1000:.2f} mm ({boom_lam:.2f} lambda) => Gain ~ {perf['gain_ieee_dbi']:.2f} dBi ({perf['gain_ieee_dbd']:.2f} dBd)",
            ],
            "assumptions": assumptions + ["Boom correction for metallic vs insulated boom mount is not applied."],
            "references": references + ["P. P. Viezbicke, Yagi Antenna Design, NBS Tech Note 688, 1976."],
        }

    if t == "parabolic_dish":
        d_m = require_positive("dish_diameter_m", float(params.get("dish_diameter_m", 1.2)))
        f_over_d = require_range("f_over_d", float(params.get("f_over_d", 0.40)), 0.25, 0.80)
        eta_ap = require_range("aperture_efficiency", float(params.get("aperture_efficiency", 0.60)), 0.30, 0.85)
        area = math.pi * (d_m ** 2) / 4.0
        a_eff = eta_ap * area
        gain_lin = eta_ap * ((math.pi * d_m / lam) ** 2)
        focal_m = f_over_d * d_m
        depth_m = (d_m ** 2) / (16.0 * focal_m)
        hpbw_deg = 70.0 * (lam / d_m)
        fnbw_deg = 2.0 * hpbw_deg
        perf = _efficiency_metrics(50.0, 0.0, gain_lin / eta_ap, complex(50.0, 0.0), z0)
        # Override IEEE gain to reflect aperture efficiency directly
        perf["gain_ieee_linear"] = round(gain_lin, 2)
        perf["gain_ieee_dbi"] = round(db_from_linear(gain_lin), 3)
        perf["gain_ieee_dbd"] = round(dbi_to_dbd(db_from_linear(gain_lin)), 3)
        perf["gain_realized_dbi"] = perf["gain_ieee_dbi"]
        perf["aperture_efficiency_pct"] = round(eta_ap * 100.0, 1)
        perf["hpbw_deg"] = round(hpbw_deg, 2)
        perf["fnbw_deg"] = round(fnbw_deg, 2)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "dish_diameter_D": length_conversions(d_m),
                "focal_length_f": length_conversions(focal_m),
                "dish_depth": length_conversions(depth_m),
                "physical_aperture_m2": round(area, 4),
                "effective_aperture_m2": round(a_eff, 4),
                "f_over_d": f_over_d,
            },
            "performance": perf,
            "formula_steps": [
                f"Aperture area A = pi * D^2 / 4 = {area:.4f} m^2",
                f"Effective aperture A_eff = eta_ap * A = {a_eff:.4f} m^2 (eta_ap = {eta_ap:.2f})",
                f"Gain G = eta_ap * (pi * D / lambda)^2 = {gain_lin:.2f} ({perf['gain_ieee_dbi']:.2f} dBi)",
                f"Focal length f = (f/D) * D = {focal_m:.3f} m; Dish depth d = D^2/(16*f) = {depth_m*1000:.2f} mm",
                f"Tapered HPBW ~ 70 * lambda / D = {hpbw_deg:.2f} deg",
            ],
            "assumptions": assumptions + ["HPBW = 70*lambda/D assumes ~10 dB edge taper illumination."],
            "references": references,
        }

    if t == "horn":
        a_h = require_positive("aperture_width_a_m", float(params.get("aperture_width_a_m", 2.5 * lam)))
        b_e = require_positive("aperture_height_b_m", float(params.get("aperture_height_b_m", 1.8 * lam)))
        eta_ap = require_range("aperture_efficiency", float(params.get("aperture_efficiency", 0.51)), 0.35, 0.80)
        area = a_h * b_e
        gain_lin = eta_ap * (4.0 * math.pi * area) / (lam * lam)
        hpbw_e = 56.0 * (lam / b_e)
        hpbw_h = 67.0 * (lam / a_h)
        # Standard TE10 waveguide feed (~0.7*lam x 0.35*lam)
        a_wg = 0.72 * lam
        b_wg = 0.36 * lam
        fc_10 = C0 / (2.0 * a_wg)
        # Optimum horn flare lengths (phase error s <= 0.25, t <= 0.375)
        rho_e = (b_e ** 2) / (8.0 * 0.25 * lam)
        rho_h = (a_h ** 2) / (8.0 * 0.375 * lam)
        perf = _efficiency_metrics(50.0, 0.0, gain_lin / eta_ap, complex(50.0, 0.0), z0)
        perf["gain_ieee_linear"] = round(gain_lin, 2)
        perf["gain_ieee_dbi"] = round(db_from_linear(gain_lin), 3)
        perf["gain_ieee_dbd"] = round(dbi_to_dbd(db_from_linear(gain_lin)), 3)
        perf["gain_realized_dbi"] = perf["gain_ieee_dbi"]
        perf["e_plane_hpbw_deg"] = round(hpbw_e, 2)
        perf["h_plane_hpbw_deg"] = round(hpbw_h, 2)
        perf["waveguide_te10_cutoff_ghz"] = round(fc_10 / 1e9, 3)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "aperture_width_aH": length_conversions(a_h),
                "aperture_height_bE": length_conversions(b_e),
                "waveguide_a": length_conversions(a_wg),
                "waveguide_b": length_conversions(b_wg),
                "opt_flare_rhoE": length_conversions(rho_e),
                "opt_flare_rhoH": length_conversions(rho_h),
                "aperture_area_cm2": round(area * 1e4, 2),
            },
            "performance": perf,
            "formula_steps": [
                f"Aperture area A_p = a_H * b_E = {area*1e4:.2f} cm^2",
                f"Gain G = eta_ap * 4*pi*A_p / lambda^2 = {perf['gain_ieee_dbi']:.2f} dBi (eta_ap = {eta_ap:.2f})",
                f"E-plane HPBW ~ 56*lambda/b_E = {hpbw_e:.2f} deg; H-plane HPBW ~ 67*lambda/a_H = {hpbw_h:.2f} deg",
                f"Optimum flare lengths: rho_E = {rho_e*1000:.1f} mm, rho_H = {rho_h*1000:.1f} mm",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "microstrip_patch":
        shape = str(params.get("patch_shape", "rectangular")).lower()
        er = float(params.get("er", 4.4))
        h_mm = float(params.get("substrate_thickness_mm", 1.6))
        tan_d = float(params.get("loss_tangent", 0.02))
        if shape == "circular":
            res = _calculate_patch_circular(lam, freq_hz, er, h_mm, tan_d, z0)
        else:
            res = _calculate_patch_rectangular(lam, freq_hz, er, h_mm, tan_d, z0)
        res["antenna_type"] = t
        res["category"] = "directional"
        res["wave"] = wave
        res["assumptions"] = assumptions + ["Transmission-line / cavity model assumes electrically thin substrate (h << lambda_g)."]
        res["references"] = references
        return res

    if t == "microstrip_array":
        m_el = int(require_range("rows_M", float(params.get("rows_M", 2)), 1, 16))
        n_el = int(require_range("cols_N", float(params.get("cols_N", 2)), 1, 16))
        er = float(params.get("er", 3.55))
        h_mm = float(params.get("substrate_thickness_mm", 0.813))
        tan_d = float(params.get("loss_tangent", 0.0027))
        spacing_lam = require_range("spacing_lambda", float(params.get("spacing_lambda", 0.70)), 0.5, 0.95)
        elem = _calculate_patch_rectangular(lam, freq_hz, er, h_mm, tan_d, z0)
        elem_gain_lin = 10.0 ** (elem["performance"]["gain_ieee_dbi"] / 10.0)
        n_tot = m_el * n_el
        feed_loss_db = 0.25 * math.log2(max(1, n_tot))
        arr_gain_dbi = db_from_linear(elem_gain_lin * n_tot) - feed_loss_db
        d_m = spacing_lam * lam
        zq_100_to_50 = math.sqrt(50.0 * 100.0)
        perf = dict(elem["performance"])
        perf["element_gain_dbi"] = elem["performance"]["gain_ieee_dbi"]
        perf["array_gain_dbi"] = round(arr_gain_dbi, 2)
        perf["array_gain_dbd"] = round(dbi_to_dbd(arr_gain_dbi), 2)
        perf["feed_network_loss_est_db"] = round(feed_loss_db, 2)
        perf["quarter_wave_transformer_100_to_50_ohm"] = round(zq_100_to_50, 2)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                **elem["dimensions"],
                "array_layout": f"{m_el} x {n_el} ({n_tot} elements)",
                "element_spacing": length_conversions(d_m),
                "total_array_width": length_conversions(n_el * d_m + elem["dimensions"]["patch_width_W"]["m"]),
                "total_array_height": length_conversions(m_el * d_m + elem["dimensions"]["patch_length_L"]["m"]),
            },
            "substrate": elem["substrate"],
            "performance": perf,
            "formula_steps": elem["formula_steps"] + [
                f"Array factor boost = 10*log10({n_tot}) = +{10*math.log10(n_tot):.2f} dB",
                f"Corporate feed loss est = {feed_loss_db:.2f} dB => Array Gain ~ {arr_gain_dbi:.2f} dBi",
                f"2-way Wilkinson/T-junction quarter-wave transformer (100->50 ohm) Z_q = sqrt(50*100) = {zq_100_to_50:.2f} ohm",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "helical":
        c_lam = require_range("circumference_lambda", float(params.get("circumference_lambda", 1.0)), 0.75, 1.33)
        pitch_deg = require_range("pitch_angle_deg", float(params.get("pitch_angle_deg", 12.5)), 10.0, 16.0)
        n_turns = int(require_range("num_turns", float(params.get("num_turns", 8)), 3, 40))
        c_m = c_lam * lam
        d_m = c_m / math.pi
        s_m = c_m * math.tan(math.radians(pitch_deg))
        l_ax = n_turns * s_m
        # Kraus empirical axial-mode formulas (clearly labeled empirical vs conservative)
        gain_kraus = 15.0 * n_turns * (c_lam ** 2) * (s_m / lam)
        gain_cons = 12.0 * n_turns * (c_lam ** 2) * (s_m / lam)
        hpbw_deg = 52.0 / (c_lam * math.sqrt(n_turns * (s_m / lam)))
        z_in_ohm = 140.0 * c_lam
        ar_lin = (2.0 * n_turns + 1.0) / (2.0 * n_turns)
        perf = _efficiency_metrics(z_in_ohm, 1.0, gain_cons, complex(z_in_ohm, 0.0), z0)
        perf["kraus_empirical_gain_dbi"] = round(db_from_linear(gain_kraus), 2)
        perf["conservative_gain_dbi"] = round(db_from_linear(gain_cons), 2)
        perf["hpbw_deg"] = round(hpbw_deg, 2)
        perf["axial_ratio_linear"] = round(ar_lin, 3)
        perf["axial_ratio_db"] = round(20.0 * math.log10(ar_lin), 2)
        perf["polarization"] = str(params.get("hand", "RHCP"))
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "circumference_C": length_conversions(c_m),
                "helix_diameter_D": length_conversions(d_m),
                "turn_spacing_S": length_conversions(s_m),
                "axial_length_L": length_conversions(l_ax),
                "ground_cup_diameter": length_conversions(0.8 * lam),
                "num_turns": n_turns,
                "pitch_angle_deg": pitch_deg,
            },
            "performance": perf,
            "formula_steps": [
                f"C = {c_lam:.2f}*lambda = {c_m*1000:.2f} mm => D = C/pi = {d_m*1000:.2f} mm",
                f"S = C*tan({pitch_deg:.1f} deg) = {s_m*1000:.2f} mm, Axial length = N*S = {l_ax*1000:.1f} mm",
                f"Kraus Gain = 15*N*(C/lam)^2*(S/lam) = {perf['kraus_empirical_gain_dbi']:.2f} dBi (conservative 12x = {perf['conservative_gain_dbi']:.2f} dBi)",
                f"HPBW ~ 52 / ((C/lam)*sqrt(N*S/lam)) = {hpbw_deg:.2f} deg; Z_in ~ 140*(C/lam) = {z_in_ohm:.1f} ohm",
                f"Axial Ratio AR = (2N+1)/(2N) = {ar_lin:.3f} ({perf['axial_ratio_db']:.2f} dB)",
            ],
            "assumptions": assumptions + ["Kraus 15*N*C^2*S/lam^3 is empirical upper bound; practical realized gain is ~1-2 dB lower."],
            "references": references + ["J. D. Kraus & R. J. Marhefka, Antennas for All Applications, 3rd Ed."],
        }

    if t == "log_periodic":
        f_max_hz = to_hz(float(params.get("f_max", freq_val * 2.0)), freq_unit)
        if f_max_hz <= freq_hz:
            raise ValueError("Upper frequency f_max must exceed lower design frequency.")
        tau = require_range("tau", float(params.get("tau", 0.88)), 0.70, 0.96)
        sigma = require_range("sigma", float(params.get("sigma", 0.15)), 0.04, 0.25)
        alpha_rad = math.atan((1.0 - tau) / (4.0 * sigma))
        lam_max = C0 / freq_hz
        lam_min = C0 / f_max_hz
        l1 = 0.5 * lam_max
        b_active = 1.1 + 7.7 * ((1.0 - tau) ** 2) / math.tan(alpha_rad)
        b_s = (f_max_hz / freq_hz) * b_active
        n_elem = max(3, int(math.ceil(1.0 + math.log(b_s) / math.log(1.0 / tau))))
        boom_len = (l1 / 2.0) * (1.0 - 1.0 / b_s) / math.tan(alpha_rad)
        gain_est_dbi = 5.5 + 10.0 * (sigma / 0.20) * (tau - 0.75) * 4.0
        gain_est_dbi = max(5.5, min(11.0, gain_est_dbi))
        perf = _efficiency_metrics(50.0, 0.5, 10.0 ** (gain_est_dbi / 10.0), complex(50.0, 0.0), z0)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "longest_element_L1": length_conversions(l1),
                "shortest_element_LN": length_conversions(0.5 * lam_min),
                "boom_length": length_conversions(boom_len),
                "apex_half_angle_deg": round(math.degrees(alpha_rad), 2),
                "num_elements": n_elem,
                "tau": tau,
                "sigma": sigma,
            },
            "performance": perf,
            "formula_steps": [
                f"Apex half-angle alpha = atan((1-tau)/(4*sigma)) = {math.degrees(alpha_rad):.2f} deg",
                f"Active-region bandwidth B_ar = {b_active:.2f}; Structure BW B_s = {b_s:.2f}",
                f"Elements N = 1 + ceil(ln(B_s)/ln(1/tau)) = {n_elem}; Longest L1 = {l1*1000:.1f} mm",
                f"Boom length = {boom_len*1000:.1f} mm; Gain ~ {gain_est_dbi:.2f} dBi across {freq_hz/1e6:.1f}-{f_max_hz/1e6:.1f} MHz",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "phased_array":
        n_el = int(require_range("num_elements", float(params.get("num_elements", 8)), 2, 64))
        d_lam = require_range("spacing_lambda", float(params.get("spacing_lambda", 0.50)), 0.25, 1.50)
        theta0_deg = require_range("steering_angle_deg", float(params.get("steering_angle_deg", 0.0)), -70.0, 70.0)
        d_m = d_lam * lam
        beta_rad = -2.0 * math.pi * d_lam * math.sin(math.radians(theta0_deg))
        beta_deg = math.degrees(beta_rad)
        # Grating-lobe free max spacing
        d_max_lam = 1.0 / (1.0 + abs(math.sin(math.radians(theta0_deg))))
        grating_free = d_lam < d_max_lam
        # Broadside/steered HPBW approximation (Balanis Eq. 6-22)
        cos_t0 = max(0.25, math.cos(math.radians(theta0_deg)))
        hpbw_deg = math.degrees(0.886 / (n_el * d_lam * cos_t0))
        dir_lin = 2.0 * n_el * d_lam * 1.64 * cos_t0 if d_lam <= 1.0 else n_el * 1.64
        dir_lin = max(1.64, n_el * min(2.0 * d_lam, 1.0) * 1.64 * cos_t0)
        perf = _efficiency_metrics(50.0, 0.5, dir_lin, complex(50.0, 0.0), z0)
        perf["hpbw_deg"] = round(hpbw_deg, 2)
        perf["progressive_phase_shift_deg"] = round(beta_deg, 2)
        perf["grating_lobe_free"] = grating_free
        perf["max_grating_free_spacing_lambda"] = round(d_max_lam, 4)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "num_elements_N": n_el,
                "element_spacing": length_conversions(d_m),
                "total_aperture_length": length_conversions((n_el - 1) * d_m),
                "steering_angle_deg": theta0_deg,
            },
            "performance": perf,
            "formula_steps": [
                f"Element spacing d = {d_lam:.3f}*lambda = {d_m*1000:.2f} mm",
                f"Progressive phase shift beta = -k*d*sin(theta0) = {beta_deg:.2f} deg/element",
                f"Grating-lobe limit d/lambda < 1/(1+|sin(theta0)|) = {d_max_lam:.4f} => {'SAFE' if grating_free else 'GRATING LOBES PRESENT'}",
                f"Steered HPBW ~ {hpbw_deg:.2f} deg; Array Directivity ~ {perf['directivity_dbi']:.2f} dBi",
            ],
            "assumptions": assumptions + ["Uniform amplitude excitation assumed (-13.26 dB first sidelobe)."],
            "references": references,
        }

    if t == "slot":
        cavity_backed = bool(params.get("cavity_backed", True))
        l_slot = 0.5 * lam * 0.96
        w_slot = 0.03 * lam
        # Babinet's principle: Z_slot = eta0^2 / (4 * Z_dipole)
        z_dip = complex(73.13, 0.0)
        z_slot = (ETA0 ** 2) / (4.0 * z_dip)
        dir_lin = 3.286 if cavity_backed else 1.643
        perf = _efficiency_metrics(z_slot.real, 1.0, dir_lin, z_slot, z0)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "slot_length": length_conversions(l_slot),
                "slot_width": length_conversions(w_slot),
                "cavity_depth": length_conversions(0.25 * lam) if cavity_backed else length_conversions(0.0),
            },
            "performance": perf,
            "formula_steps": [
                f"Resonant slot length L ~ 0.48*lambda = {l_slot*1000:.2f} mm, width w ~ 0.03*lambda = {w_slot*1000:.2f} mm",
                f"Babinet dual impedance Z_slot = eta0^2 / (4 * Z_dipole) = {z_slot.real:.1f} ohm",
                "Note: Offset-feed along slot reduces Z_in from ~485 ohm toward 50 ohm.",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    if t == "panel":
        n_v = int(require_range("vertical_elements", float(params.get("vertical_elements", 4)), 1, 16))
        az_hpbw = require_range("azimuth_hpbw_deg", float(params.get("azimuth_hpbw_deg", 65.0)), 30.0, 120.0)
        d_v = 0.75 * lam
        reflector_dist = 0.25 * lam
        el_hpbw = 50.8 / max(0.5, (n_v * d_v) / lam)
        # Approximate sector panel directivity: D ~ 32400 / (az_HPBW * el_HPBW)
        dir_lin = (32400.0 / (az_hpbw * el_hpbw)) * 0.85
        perf = _efficiency_metrics(50.0, 1.5, dir_lin, complex(50.0, 0.0), z0)
        perf["azimuth_hpbw_deg"] = az_hpbw
        perf["elevation_hpbw_deg"] = round(el_hpbw, 2)
        return {
            "antenna_type": t,
            "category": "directional",
            "wave": wave,
            "dimensions": {
                "vertical_elements": n_v,
                "vertical_spacing": length_conversions(d_v),
                "reflector_standoff": length_conversions(reflector_dist),
                "panel_height": length_conversions(n_v * d_v + 0.2 * lam),
                "panel_width": length_conversions(0.65 * lam),
            },
            "performance": perf,
            "formula_steps": [
                f"Vertical array height ~ {n_v * d_v * 1000:.1f} mm ({n_v} elements @ 0.75*lambda)",
                f"Reflector backplane standoff = lambda/4 = {reflector_dist*1000:.1f} mm",
                f"Azimuth HPBW = {az_hpbw:.1f} deg, Elevation HPBW ~ {el_hpbw:.1f} deg => Gain ~ {perf['gain_ieee_dbi']:.2f} dBi",
            ],
            "assumptions": assumptions,
            "references": references,
        }

    raise ValueError(f"Unsupported antenna_type '{antenna_type}'.")
