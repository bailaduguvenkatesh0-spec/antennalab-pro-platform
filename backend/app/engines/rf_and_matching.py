"""RF Link Budget, Impedance Matching (Complex Z, L-Network, QWT), Efficiency, and Polarization engines."""

from __future__ import annotations

import cmath
import math
from typing import Any

from app.core.constants import C0, require_positive, require_range, to_hz


def calculate_impedance_matching(
    r_load: float,
    x_load: float,
    z0: float = 50.0,
    freq_value: float = 2400.0,
    freq_unit: str = "MHz",
    tx_power_w: float = 1.0,
) -> dict[str, Any]:
    """Evaluate complex load Z_L = R + jX against Z0, plus QWT and L-network solutions."""
    require_positive("r_load", r_load)
    require_positive("z0", z0)
    require_positive("tx_power_w", tx_power_w)
    freq_hz = to_hz(freq_value, freq_unit)
    omega = 2.0 * math.pi * freq_hz
    lam = C0 / freq_hz

    z_l = complex(r_load, x_load)
    gamma = (z_l - z0) / (z_l + z0)
    mag_g = abs(gamma)
    ang_g_deg = math.degrees(cmath.phase(gamma))

    vswr = float("inf") if mag_g >= 0.999999 else (1.0 + mag_g) / (1.0 - mag_g)
    rl_db = 0.0 if mag_g <= 0.0 else (-20.0 * math.log10(max(1e-9, mag_g)))
    mismatch_eff = max(0.0, 1.0 - mag_g * mag_g)
    mismatch_loss_db = 99.0 if mismatch_eff <= 1e-9 else (-10.0 * math.log10(mismatch_eff))
    p_refl_w = tx_power_w * (mag_g * mag_g)
    p_deliv_w = tx_power_w - p_refl_w

    # Quarter-wave transformer (for real part R_L)
    zq_ohm = math.sqrt(z0 * r_load)

    # Analytical L-network matching (lossless, Pozar Sec. 5.1)
    y_l = 1.0 / z_l
    g_l = y_l.real
    b_l = y_l.imag
    l_solutions: list[dict[str, Any]] = []

    if r_load > z0:
        # Shunt B across Z_L, then series X
        radicand = g_l * ((1.0 / z0) - g_l)
        if radicand >= 0.0:
            for sign in (1.0, -1.0):
                b = sign * math.sqrt(radicand) - b_l
                # Z1 = 1 / (G_L + j*(B + B_L)) => X must cancel Im(Z1) = -(B + B_L) / |Y1|^2
                x = (b + b_l) / (g_l * g_l + (b + b_l) ** 2)
                l_solutions.append(_describe_l_net("Shunt at Load -> Series at Source", b, x, omega))
    else:
        # Series X with Z_L, then shunt B across source (when R_L < Z0)
        radicand = r_load * (z0 - r_load)
        if radicand >= 0.0:
            for sign in (1.0, -1.0):
                x = sign * math.sqrt(radicand) - x_load
                b = sign * math.sqrt((z0 - r_load) / r_load) / z0
                l_solutions.append(_describe_l_net("Series at Load -> Shunt at Source", b, x, omega))

    return {
        "z_load": {"real_ohm": round(r_load, 4), "imag_ohm": round(x_load, 4)},
        "z0_ohm": z0,
        "frequency_hz": freq_hz,
        "reflection_coefficient": {
            "real": round(gamma.real, 5),
            "imag": round(gamma.imag, 5),
            "magnitude": round(mag_g, 5),
            "phase_deg": round(ang_g_deg, 2),
        },
        "vswr": round(vswr, 4),
        "return_loss_db": round(rl_db, 3),
        "mismatch_efficiency_pct": round(mismatch_eff * 100.0, 3),
        "mismatch_loss_db": round(mismatch_loss_db, 4),
        "reflected_power_w": round(p_refl_w, 5),
        "delivered_power_w": round(p_deliv_w, 5),
        "quarter_wave_transformer": {
            "zq_ohm": round(zq_ohm, 3),
            "physical_length_air_mm": round((0.25 * lam) * 1000.0, 3),
            "note": "Exact for real Z_L; complex Z_L requires stub or offset feed before QWT.",
        },
        "l_network_solutions": l_solutions,
    }


def _describe_l_net(topology: str, b_shunt: float, x_series: float, omega: float) -> dict[str, Any]:
    shunt_elem = (
        {"type": "Capacitor", "value_pf": round((b_shunt / omega) * 1e12, 3)}
        if b_shunt >= 0.0
        else {"type": "Inductor", "value_nh": round((-1.0 / (omega * b_shunt)) * 1e9, 3)}
    )
    series_elem = (
        {"type": "Inductor", "value_nh": round((x_series / omega) * 1e9, 3)}
        if x_series >= 0.0
        else {"type": "Capacitor", "value_pf": round((-1.0 / (omega * x_series)) * 1e12, 3)}
    )
    return {
        "topology": topology,
        "shunt_susceptance_s": round(b_shunt, 6),
        "series_reactance_ohm": round(x_series, 4),
        "shunt_component": shunt_elem,
        "series_component": series_elem,
    }


def calculate_bandwidth_and_polarization(
    f_low_mhz: float,
    f_high_mhz: float,
    tilt_mismatch_deg: float = 0.0,
    axial_ratio_tx_db: float = 30.0,
    axial_ratio_rx_db: float = 30.0,
) -> dict[str, Any]:
    """Compute bandwidth, Q, axial ratio, and polarization loss factor (PLF)."""
    require_positive("f_low_mhz", f_low_mhz)
    require_positive("f_high_mhz", f_high_mhz)
    if f_high_mhz <= f_low_mhz:
        raise ValueError("f_high_mhz must exceed f_low_mhz.")

    bw_mhz = f_high_mhz - f_low_mhz
    f_center = 0.5 * (f_low_mhz + f_high_mhz)
    fbw = bw_mhz / f_center
    q_vswr2 = 1.0 / (math.sqrt(2.0) * fbw)

    # General elliptical polarization mismatch (Balanis Eq. 2-71 / IEEE Std 145)
    ar1 = 10.0 ** (axial_ratio_tx_db / 20.0)
    ar2 = 10.0 ** (axial_ratio_rx_db / 20.0)
    tau1 = math.atan(1.0 / max(1.0, ar1))
    tau2 = math.atan(1.0 / max(1.0, ar2))
    delta_psi = math.radians(tilt_mismatch_deg)
    # Co-handed assumption (+sin(2*tau1)*sin(2*tau2))
    plf = 0.5 + 0.5 * (
        math.sin(2.0 * tau1) * math.sin(2.0 * tau2)
        + math.cos(2.0 * tau1) * math.cos(2.0 * tau2) * math.cos(2.0 * delta_psi)
    )
    plf = max(1e-6, min(1.0, plf))
    pol_loss_db = -10.0 * math.log10(plf)

    return {
        "center_frequency_mhz": round(f_center, 4),
        "absolute_bandwidth_mhz": round(bw_mhz, 4),
        "fractional_bandwidth_pct": round(fbw * 100.0, 3),
        "approx_q_vswr2": round(q_vswr2, 3),
        "polarization_loss_factor": round(plf, 5),
        "polarization_loss_db": round(pol_loss_db, 4),
        "tx_axial_ratio_linear": round(ar1, 3),
        "rx_axial_ratio_linear": round(ar2, 3),
    }


def calculate_link_budget(
    freq_value: float,
    freq_unit: str,
    distance_km: float,
    tx_power_dbm: float,
    tx_gain_dbi: float,
    rx_gain_dbi: float,
    tx_cable_loss_db: float = 0.5,
    tx_connector_loss_db: float = 0.2,
    rx_cable_loss_db: float = 0.5,
    rx_connector_loss_db: float = 0.2,
    polarization_loss_db: float = 0.3,
    pointing_loss_db: float = 0.2,
    misc_fade_margin_db: float = 0.0,
    rx_sensitivity_dbm: float = -103.0,
) -> dict[str, Any]:
    """Complete Friis RF link budget with FSPL, EIRP, received power, link margin, and max range."""
    freq_hz = to_hz(freq_value, freq_unit)
    require_positive("distance_km", distance_km)
    for k, v in (
        ("tx_cable_loss_db", tx_cable_loss_db),
        ("tx_connector_loss_db", tx_connector_loss_db),
        ("rx_cable_loss_db", rx_cable_loss_db),
        ("rx_connector_loss_db", rx_connector_loss_db),
        ("polarization_loss_db", polarization_loss_db),
        ("pointing_loss_db", pointing_loss_db),
        ("misc_fade_margin_db", misc_fade_margin_db),
    ):
        require_range(k, v, 0.0, 100.0)

    dist_m = distance_km * 1000.0
    lam = C0 / freq_hz
    fspl_db = 20.0 * math.log10((4.0 * math.pi * dist_m) / lam)

    eirp_dbm = tx_power_dbm - tx_cable_loss_db - tx_connector_loss_db + tx_gain_dbi
    total_path_and_sys_loss_db = (
        fspl_db
        + polarization_loss_db
        + pointing_loss_db
        + rx_cable_loss_db
        + rx_connector_loss_db
        + misc_fade_margin_db
    )
    rx_power_dbm = eirp_dbm + rx_gain_dbi - total_path_and_sys_loss_db
    link_margin_db = rx_power_dbm - rx_sensitivity_dbm

    # Max range at link_margin = 0 dB (keeping all fixed losses constant)
    allowable_fspl_db = fspl_db + link_margin_db
    max_range_m = (lam / (4.0 * math.pi)) * (10.0 ** (allowable_fspl_db / 20.0))
    # First Fresnel zone radius at path midpoint & free-space propagation delay
    fresnel_r1_mid_m = 0.5 * math.sqrt(lam * dist_m)
    prop_delay_us = (dist_m / C0) * 1.0e6

    return {
        "frequency_hz": freq_hz,
        "wavelength_m": round(lam, 6),
        "distance_km": distance_km,
        "fspl_db": round(fspl_db, 3),
        "eirp_dbm": round(eirp_dbm, 3),
        "eirp_watts": round((10.0 ** (eirp_dbm / 10.0)) / 1000.0, 5),
        "received_power_dbm": round(rx_power_dbm, 3),
        "rx_sensitivity_dbm": rx_sensitivity_dbm,
        "link_margin_db": round(link_margin_db, 3),
        "link_viable": link_margin_db >= 0.0,
        "max_los_range_km": round(max_range_m / 1000.0, 3),
        "fresnel_r1_mid_m": round(fresnel_r1_mid_m, 3),
        "prop_delay_us": round(prop_delay_us, 3),
        "breakdown_steps": [
            f"FSPL = 20*log10(4*pi*d/lambda) = {fspl_db:.2f} dB @ d = {distance_km:.3f} km",
            f"EIRP = P_tx ({tx_power_dbm:.2f}) - L_tx ({tx_cable_loss_db+tx_connector_loss_db:.2f}) + G_tx ({tx_gain_dbi:.2f}) = {eirp_dbm:.2f} dBm",
            f"P_rx = EIRP - FSPL - L_pol({polarization_loss_db:.2f}) - L_point({pointing_loss_db:.2f}) - L_rx({rx_cable_loss_db+rx_connector_loss_db:.2f}) - L_fade({misc_fade_margin_db:.2f}) + G_rx({rx_gain_dbi:.2f}) = {rx_power_dbm:.2f} dBm",
            f"Link Margin = P_rx - Sens ({rx_sensitivity_dbm:.2f}) = {link_margin_db:.2f} dB",
            f"1st Fresnel Radius @ midpoint = {fresnel_r1_mid_m:.2f} m | Prop delay = {prop_delay_us:.2f} us",
        ],
    }
