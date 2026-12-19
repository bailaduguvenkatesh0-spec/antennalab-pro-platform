"""Physical constants, unit conversions, and validation utilities."""

from __future__ import annotations

import math
from typing import Literal

C0: float = 299_792_458.0  # Speed of light in vacuum (m/s)
MU0: float = 4.0e-7 * math.pi  # Permeability of free space (H/m)
EPS0: float = 1.0 / (MU0 * C0 * C0)  # Permittivity of free space (F/m)
ETA0: float = math.sqrt(MU0 / EPS0)  # Free-space intrinsic impedance (~376.7303 ohm)
DIPOLE_MAX_DIRECTIVITY: float = 1.643  # Half-wave dipole directivity (linear, 2.156 dBi)
DIPOLE_GAIN_OFFSET_DB: float = 10.0 * math.log10(DIPOLE_MAX_DIRECTIVITY)  # ~2.156 dB (commonly 2.15 dB)

FreqUnit = Literal["Hz", "kHz", "MHz", "GHz"]

FREQ_MULTIPLIERS: dict[str, float] = {
    "Hz": 1.0,
    "kHz": 1.0e3,
    "MHz": 1.0e6,
    "GHz": 1.0e9,
}


def to_hz(value: float, unit: str = "MHz") -> float:
    """Convert frequency value in Hz/kHz/MHz/GHz to Hz with strict validation."""
    if not math.isfinite(value) or value <= 0.0:
        raise ValueError("Frequency must be a finite positive number.")
    if unit not in FREQ_MULTIPLIERS:
        raise ValueError(f"Unsupported frequency unit '{unit}'. Choose from Hz, kHz, MHz, GHz.")
    return value * FREQ_MULTIPLIERS[unit]


def wavelength_m(freq_hz: float) -> float:
    """Free-space wavelength lambda = c0 / f."""
    if not math.isfinite(freq_hz) or freq_hz <= 0.0:
        raise ValueError("Frequency in Hz must be positive and finite.")
    return C0 / freq_hz


def wave_fundamentals(freq_hz: float) -> dict[str, float]:
    """Return EM wave fundamentals: lambda, T, omega, k, eta0."""
    lam = wavelength_m(freq_hz)
    return {
        "frequency_hz": freq_hz,
        "frequency_mhz": freq_hz / 1.0e6,
        "frequency_ghz": freq_hz / 1.0e9,
        "wavelength_m": lam,
        "wavelength_cm": lam * 100.0,
        "wavelength_mm": lam * 1000.0,
        "period_s": 1.0 / freq_hz,
        "omega_rad_s": 2.0 * math.pi * freq_hz,
        "wavenumber_rad_m": 2.0 * math.pi / lam,
        "eta0_ohm": ETA0,
    }


def length_conversions(meters: float) -> dict[str, float]:
    """Express a physical dimension in m, cm, and mm."""
    return {
        "m": round(meters, 6),
        "cm": round(meters * 100.0, 4),
        "mm": round(meters * 1000.0, 3),
    }


def db_from_linear(linear: float) -> float:
    if linear <= 0.0:
        return -999.0
    return 10.0 * math.log10(linear)


def linear_from_db(db: float) -> float:
    return 10.0 ** (db / 10.0)


def dbi_to_dbd(gain_dbi: float) -> float:
    return gain_dbi - 2.15


def dbd_to_dbi(gain_dbd: float) -> float:
    return gain_dbd + 2.15


def require_positive(name: str, val: float) -> float:
    if not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"{name} must be a finite positive number (got {val}).")
    return val


def require_range(name: str, val: float, low: float, high: float) -> float:
    if not math.isfinite(val) or val < low or val > high:
        raise ValueError(f"{name} must be within [{low}, {high}] (got {val}).")
    return val
