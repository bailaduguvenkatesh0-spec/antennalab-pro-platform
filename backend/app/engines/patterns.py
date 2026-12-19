"""Analytical 2D E/H-plane and 3D radiation pattern engine using NumPy."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from app.core.constants import db_from_linear, require_positive, require_range, to_hz, wavelength_m


def _extract_pattern_metrics(angles_deg: np.ndarray, pat_db: np.ndarray, max_gain_dbi: float) -> dict[str, Any]:
    """Compute main lobe angle, HPBW, FNBW, F/B ratio, and SLL from a 0..360 deg polar cut."""
    peak_idx = int(np.argmax(pat_db))
    peak_angle = float(angles_deg[peak_idx])
    peak_val = float(pat_db[peak_idx])

    # Unwrap angular distance relative to main lobe
    rel_deg = ((angles_deg - peak_angle + 180.0) % 360.0) - 180.0
    order = np.argsort(rel_deg)
    rel_sorted = rel_deg[order]
    pat_sorted = pat_db[order]

    # HPBW (-3 dB around main lobe)
    center = int(np.argmin(np.abs(rel_sorted)))
    left_angle = -180.0
    for i in range(center, -1, -1):
        if pat_sorted[i] <= peak_val - 3.0:
            left_angle = float(rel_sorted[i])
            break
    right_angle = 180.0
    for i in range(center, len(rel_sorted)):
        if pat_sorted[i] <= peak_val - 3.0:
            right_angle = float(rel_sorted[i])
            break
    hpbw = abs(right_angle - left_angle)

    # First nulls (-25 dB drop or local minimum)
    fnbw_left = -180.0
    for i in range(center - 1, 0, -1):
        if pat_sorted[i] < pat_sorted[i - 1] and pat_sorted[i] < pat_sorted[i + 1]:
            fnbw_left = float(rel_sorted[i])
            break
    fnbw_right = 180.0
    for i in range(center + 1, len(rel_sorted) - 1):
        if pat_sorted[i] < pat_sorted[i - 1] and pat_sorted[i] < pat_sorted[i + 1]:
            fnbw_right = float(rel_sorted[i])
            break
    fnbw = abs(fnbw_right - fnbw_left)

    # Backlobe at 180 deg away from main lobe
    back_idx = int(np.argmin(np.abs(np.abs(rel_sorted) - 180.0)))
    fb_ratio = max(0.0, peak_val - float(pat_sorted[back_idx]))

    # Side-lobe level (highest peak outside main beam first nulls)
    outside_main = np.abs(rel_sorted) > max(abs(fnbw_left), abs(fnbw_right), hpbw * 0.8)
    if np.any(outside_main):
        max_sl = float(np.max(pat_sorted[outside_main]))
        sll_db = max(0.0, peak_val - max_sl)
    else:
        sll_db = 30.0

    return {
        "main_lobe_deg": round(peak_angle, 1),
        "peak_gain_dbi": round(max_gain_dbi, 2),
        "hpbw_deg": round(min(360.0, hpbw), 1),
        "fnbw_deg": round(min(360.0, fnbw), 1),
        "front_to_back_db": round(fb_ratio, 2),
        "sidelobe_level_db": round(sll_db, 2),
    }


def _pattern_field_fn(pattern_type: str, params: dict[str, Any]):
    """Return normalized E-field magnitude function f(theta_rad, phi_rad) and nominal peak gain dBi."""
    t = pattern_type.lower().strip()
    freq_hz = to_hz(float(params.get("frequency", 2400.0)), str(params.get("frequency_unit", "MHz")))
    lam = wavelength_m(freq_hz)

    if t in ("dipole", "half_wave_dipole"):
        def f_dip(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            s = np.sin(theta)
            safe_s = np.where(np.abs(s) < 1e-6, 1e-6, s)
            val = np.abs(np.cos(0.5 * np.pi * np.cos(theta)) / safe_s)
            return np.where(np.abs(s) < 1e-6, 0.0, val)
        return f_dip, 2.15

    if t in ("monopole", "quarter_wave_monopole"):
        def f_mono(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            s = np.sin(theta)
            safe_s = np.where(np.abs(s) < 1e-6, 1e-6, s)
            val = np.abs(np.cos(0.5 * np.pi * np.cos(theta)) / safe_s)
            upper = np.where(theta <= 0.5 * np.pi, val, 0.05 * val)  # Upper hemisphere over PEC ground
            return np.where(np.abs(s) < 1e-6, 0.0, upper)
        return f_mono, 5.17

    if t in ("yagi", "yagi_uda"):
        n_dir = int(require_range("num_directors", float(params.get("num_directors", 4)), 1, 20))
        boom_lam = 0.20 + 0.25 * n_dir
        gain_dbi = db_from_linear(3.2 + 6.8 * boom_lam)
        # Endfire Hansen-Woodyard style directional model aligned along +X (theta=90, phi=0)
        def f_yagi(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            cos_psi = np.sin(theta) * np.cos(phi)  # Boresight along +X
            psi = np.arccos(np.clip(cos_psi, -1.0, 1.0))
            n_eff = max(2, n_dir + 1)
            u = 0.25 * np.pi * (1.0 - cos_psi)
            safe_u = np.where(np.abs(u) < 1e-6, 1e-6, u)
            af = np.where(np.abs(u) < 1e-6, 1.0, np.abs(np.sin(n_eff * safe_u) / (n_eff * np.sin(safe_u))))
            fb_cardioid = np.clip(0.55 + 0.45 * cos_psi, 0.08, 1.0)
            return fb_cardioid * (0.12 + 0.88 * af) * np.power(np.clip(np.cos(psi / 2.0), 0.04, 1.0), 0.8)
        return f_yagi, gain_dbi

    if t in ("patch", "microstrip_patch"):
        er = float(params.get("er", 4.4))
        w_lam = 0.5 * math.sqrt(2.0 / (er + 1.0))
        l_lam = 0.49 / math.sqrt(er)
        def f_patch(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            # Z-directed broadside patch over ground plane (theta <= 90 deg)
            arg_h = math.pi * w_lam * np.sin(theta) * np.sin(phi)
            sinc_h = np.where(np.abs(arg_h) < 1e-6, 1.0, np.sin(arg_h) / np.where(np.abs(arg_h) < 1e-6, 1.0, arg_h))
            e_pat = np.cos(math.pi * l_lam * np.sin(theta) * np.cos(phi))
            h_pat = sinc_h * np.cos(theta)
            front = np.where(theta <= 0.5 * np.pi, np.abs(e_pat * h_pat), 0.03 * np.abs(e_pat))
            return front
        return f_patch, 6.8

    if t == "helical":
        n_turns = int(require_range("num_turns", float(params.get("num_turns", 8)), 3, 40))
        c_lam = float(params.get("circumference_lambda", 1.0))
        s_lam = c_lam * math.tan(math.radians(12.5))
        gain_dbi = db_from_linear(12.0 * n_turns * (c_lam ** 2) * s_lam)
        def f_helix(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            # Hansen-Woodyard axial mode along +Z (theta=0)
            psi = 2.0 * math.pi * s_lam * (np.cos(theta) - 1.0) - (math.pi / n_turns)
            half_psi = psi / 2.0
            sin_half = np.sin(half_psi)
            safe_sin = np.where(np.abs(sin_half) < 1e-6, 1e-6, sin_half)
            af = np.where(np.abs(sin_half) < 1e-6, 1.0, np.abs(np.sin(n_turns * half_psi) / (n_turns * safe_sin)))
            pat = np.abs(np.cos(theta)) * af
            return np.where(theta <= 0.55 * np.pi, pat, 0.04 * pat)
        return f_helix, gain_dbi

    if t == "horn":
        a_lam = float(params.get("aperture_width_a_m", 2.5 * lam)) / lam
        b_lam = float(params.get("aperture_height_b_m", 1.8 * lam)) / lam
        gain_dbi = db_from_linear(0.51 * 4.0 * math.pi * a_lam * b_lam)
        def f_horn(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            ux = math.pi * a_lam * np.sin(theta) * np.cos(phi)
            uy = math.pi * b_lam * np.sin(theta) * np.sin(phi)
            # H-plane TE10 cos taper * E-plane uniform sinc
            denom_h = 1.0 - (2.0 * ux / math.pi) ** 2
            h_f = np.where(np.abs(denom_h) < 1e-4, math.pi / 4.0, np.cos(ux) / np.where(np.abs(denom_h) < 1e-4, 1.0, denom_h))
            e_f = np.where(np.abs(uy) < 1e-6, 1.0, np.sin(uy) / np.where(np.abs(uy) < 1e-6, 1.0, uy))
            obliq = 0.5 * (1.0 + np.cos(theta))
            pat = np.abs(h_f * e_f * obliq)
            return np.where(theta <= 0.55 * np.pi, pat, 0.02 * pat)
        return f_horn, gain_dbi

    if t in ("parabolic_dish", "dish"):
        d_m = require_positive("dish_diameter_m", float(params.get("dish_diameter_m", 1.2)))
        eta_ap = float(params.get("aperture_efficiency", 0.60))
        d_lam = d_m / lam
        gain_dbi = db_from_linear(eta_ap * ((math.pi * d_lam) ** 2))
        from scipy.special import j1
        def f_dish(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            u = math.pi * d_lam * np.sin(theta)
            safe_u = np.where(np.abs(u) < 1e-6, 1e-6, u)
            airy = np.where(np.abs(u) < 1e-6, 1.0, np.abs(2.0 * j1(safe_u) / safe_u))
            return np.where(theta <= 0.5 * np.pi, airy * (0.5 * (1.0 + np.cos(theta))), 0.005)
        return f_dish, gain_dbi

    if t == "phased_array":
        n_el = int(require_range("num_elements", float(params.get("num_elements", 8)), 2, 64))
        d_lam = require_range("spacing_lambda", float(params.get("spacing_lambda", 0.5)), 0.25, 1.5)
        theta0_deg = require_range("steering_angle_deg", float(params.get("steering_angle_deg", 0.0)), -70.0, 70.0)
        beta = -2.0 * math.pi * d_lam * math.sin(math.radians(theta0_deg))
        gain_dbi = db_from_linear(max(1.64, n_el * min(2.0 * d_lam, 1.0) * 1.64 * max(0.25, math.cos(math.radians(theta0_deg)))))
        def f_arr(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
            # Linear array along X-axis; scan angle theta0 measured from +Z broadside in XZ plane
            sin_t_cos_p = np.sin(theta) * np.cos(phi)
            psi = 2.0 * math.pi * d_lam * sin_t_cos_p + beta
            half_psi = 0.5 * psi
            s_hp = np.sin(half_psi)
            safe_s = np.where(np.abs(s_hp) < 1e-6, 1e-6, s_hp)
            af = np.where(np.abs(s_hp) < 1e-6, 1.0, np.abs(np.sin(n_el * half_psi) / (n_el * safe_s)))
            # Pure cosine element factor over ground (no artificial +0.1 sidelobe floor)
            elem = np.maximum(0.01, np.abs(np.cos(theta)))
            return af * elem
        return f_arr, gain_dbi

    raise ValueError(f"Unsupported pattern antenna type '{pattern_type}'.")


def generate_radiation_pattern(pattern_type: str, params: dict[str, Any]) -> dict[str, Any]:
    """Generate 2D E-plane, 2D H-plane, and 3D surface arrays + extracted beam metrics."""
    f_field, peak_gain_dbi = _pattern_field_fn(pattern_type, params)

    # 2D full-circle cuts (0..360 deg in 1 deg steps)
    deg = np.arange(0, 361, 1, dtype=float)
    rad = np.radians(deg)

    # E-plane (phi = 0, theta = -180..180 mapped to 0..360)
    theta_e = np.where(deg <= 180.0, rad, 2.0 * math.pi - rad)
    phi_e = np.where(deg <= 180.0, 0.0, math.pi)
    e_mag = f_field(theta_e, phi_e)
    e_mag = e_mag / max(1e-9, float(np.max(e_mag)))
    e_db_norm = np.maximum(-40.0, 20.0 * np.log10(np.maximum(1e-4, e_mag)))
    e_dbi = peak_gain_dbi + e_db_norm

    # H-plane: dipole/monopole/yagi share XY horizontal plane (theta=90, phi=0..360);
    # Z-boresight antennas (patch/helix/horn/dish/array) use YZ (phi=90 deg)
    if pattern_type.lower().strip() in ("dipole", "half_wave_dipole", "monopole", "quarter_wave_monopole", "yagi", "yagi_uda"):
        theta_h = np.full_like(rad, 0.5 * np.pi)
        phi_h = rad
    else:
        theta_h = np.where(deg <= 180.0, rad, 2.0 * math.pi - rad)
        phi_h = np.where(deg <= 180.0, 0.5 * np.pi, 1.5 * np.pi)
    h_mag = f_field(theta_h, phi_h)
    h_mag = h_mag / max(1e-9, float(np.max(h_mag)))
    h_db_norm = np.maximum(-40.0, 20.0 * np.log10(np.maximum(1e-4, h_mag)))
    h_dbi = peak_gain_dbi + h_db_norm

    # 3D mesh (37 theta x 73 phi for responsive Plotly rendering)
    th_1d = np.linspace(0.0, math.pi, 37)
    ph_1d = np.linspace(0.0, 2.0 * math.pi, 73)
    TH, PH = np.meshgrid(th_1d, ph_1d, indexing="ij")
    r_3d = f_field(TH, PH)
    r_3d = r_3d / max(1e-9, float(np.max(r_3d)))
    r_db_3d = np.maximum(-30.0, 20.0 * np.log10(np.maximum(1e-4, r_3d)))
    # Map (-30..0 dB) to positive radius (0.05..1.0) for clean 3D lobe visualization
    r_vis = np.clip((r_db_3d + 30.0) / 30.0, 0.02, 1.0)
    X = r_vis * np.sin(TH) * np.cos(PH)
    Y = r_vis * np.sin(TH) * np.sin(PH)
    Z = r_vis * np.cos(TH)

    metrics_e = _extract_pattern_metrics(deg, e_dbi, peak_gain_dbi)

    return {
        "antenna_type": pattern_type,
        "pattern_basis": "ideal_analytical",
        "disclaimer": "Ideal analytical far-field pattern (not a full-wave NEC-2 or FEM/FDTD simulation).",
        "metrics": metrics_e,
        "e_plane": {
            "angles_deg": deg.tolist(),
            "gain_dbi": [round(float(v), 2) for v in e_dbi],
            "norm_db": [round(float(v), 2) for v in e_db_norm],
            "norm_linear": [round(float(v), 4) for v in e_mag],
        },
        "h_plane": {
            "angles_deg": deg.tolist(),
            "gain_dbi": [round(float(v), 2) for v in h_dbi],
            "norm_db": [round(float(v), 2) for v in h_db_norm],
            "norm_linear": [round(float(v), 4) for v in h_mag],
        },
        "pattern_3d": {
            "x": np.round(X, 4).tolist(),
            "y": np.round(Y, 4).tolist(),
            "z": np.round(Z, 4).tolist(),
            "gain_dbi": np.round(peak_gain_dbi + r_db_3d, 2).tolist(),
        },
    }
