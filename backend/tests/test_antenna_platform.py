"""Comprehensive Pytest suite for AntennaLab Pro backend engines, SQLite catalog, API, and exports."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.core.constants import ETA0, to_hz, wave_fundamentals
from app.db.database import init_db, list_antennas, list_formula_categories, list_substrates
from app.engines.antennas import calculate_antenna
from app.engines.patterns import generate_radiation_pattern
from app.engines.rf_and_matching import (
    calculate_bandwidth_and_polarization,
    calculate_impedance_matching,
    calculate_link_budget,
)
from app.main import app


def test_wave_fundamentals_and_units():
    assert math.isclose(to_hz(2.4, "GHz"), 2.4e9, rel_tol=1e-9)
    assert math.isclose(to_hz(433.0, "MHz"), 433.0e6, rel_tol=1e-9)
    assert math.isclose(to_hz(500.0, "kHz"), 500.0e3, rel_tol=1e-9)
    w = wave_fundamentals(1.0e9)
    assert math.isclose(w["wavelength_m"], 0.299792458, rel_tol=1e-6)
    assert math.isclose(w["eta0_ohm"], ETA0, rel_tol=1e-9)
    with pytest.raises(ValueError):
        to_hz(-10.0, "MHz")


def test_all_20_antenna_calculators():
    omni_ids = [
        "dipole", "half_wave_dipole", "quarter_wave_monopole", "whip",
        "rubber_duck", "collinear", "sleeve_dipole", "discone", "ground_plane", "vertical",
    ]
    dir_ids = [
        "yagi_uda", "parabolic_dish", "horn", "microstrip_patch", "helical",
        "log_periodic", "phased_array", "slot", "microstrip_array", "panel",
    ]
    for ant_id in omni_ids + dir_ids:
        res = calculate_antenna(ant_id, {"frequency": 2450.0, "frequency_unit": "MHz"})
        assert res["antenna_type"] == ant_id
        assert res["wave"]["wavelength_mm"] == pytest.approx(122.364, abs=0.1)
        assert "performance" in res and len(res["formula_steps"]) >= 2

    # Specific physics assertions
    dip = calculate_antenna("half_wave_dipole", {"frequency": 433.0, "frequency_unit": "MHz"})
    assert 310.0 < dip["dimensions"]["practical_total_length"]["mm"] < 346.0
    assert dip["performance"]["directivity_dbi"] == pytest.approx(2.15, abs=0.1)

    mono = calculate_antenna("quarter_wave_monopole", {"frequency": 868.0, "frequency_unit": "MHz"})
    assert mono["performance"]["directivity_dbi"] == pytest.approx(5.17, abs=0.05)

    patch_rect = calculate_antenna(
        "microstrip_patch",
        {"frequency": 2450.0, "frequency_unit": "MHz", "patch_shape": "rectangular", "er": 4.4, "substrate_thickness_mm": 1.6, "loss_tangent": 0.02},
    )
    assert 35.0 < patch_rect["dimensions"]["patch_width_W"]["mm"] < 40.0
    assert 26.0 < patch_rect["dimensions"]["patch_length_L"]["mm"] < 32.0

    patch_circ = calculate_antenna(
        "microstrip_patch",
        {"frequency": 2450.0, "frequency_unit": "MHz", "patch_shape": "circular", "er": 4.4, "substrate_thickness_mm": 1.6, "loss_tangent": 0.02},
    )
    assert 14.0 < patch_circ["dimensions"]["physical_radius_a"]["mm"] < 20.0

    dish = calculate_antenna("parabolic_dish", {"frequency": 5.8, "frequency_unit": "GHz", "dish_diameter_m": 1.2, "aperture_efficiency": 0.6})
    assert dish["performance"]["gain_ieee_dbi"] == pytest.approx(35.05, abs=0.3)

    arr = calculate_antenna("phased_array", {"frequency": 2.4, "frequency_unit": "GHz", "num_elements": 8, "spacing_lambda": 0.5, "steering_angle_deg": 30.0})
    assert arr["performance"]["grating_lobe_free"] is True
    assert arr["performance"]["progressive_phase_shift_deg"] == pytest.approx(-90.0, abs=0.1)


def test_matching_polarization_and_link_budget():
    m1 = calculate_impedance_matching(r_load=73.13, x_load=42.5, z0=50.0, freq_value=433.0, freq_unit="MHz")
    assert 1.8 < m1["vswr"] < 2.5
    assert len(m1["l_network_solutions"]) == 2

    m2 = calculate_impedance_matching(r_load=25.0, x_load=-10.0, z0=50.0, freq_value=2450.0, freq_unit="MHz")
    assert len(m2["l_network_solutions"]) == 2
    assert m2["quarter_wave_transformer"]["zq_ohm"] == pytest.approx(math.sqrt(50.0 * 25.0), rel=1e-3)

    # Ideal LP (AR=100dB) to Ideal CP (AR=0dB) = ~3.01 dB loss
    bp = calculate_bandwidth_and_polarization(2400.0, 2483.5, tilt_mismatch_deg=0.0, axial_ratio_tx_db=80.0, axial_ratio_rx_db=0.0)
    assert bp["polarization_loss_db"] == pytest.approx(3.01, abs=0.05)

    lb = calculate_link_budget(
        freq_value=2450.0,
        freq_unit="MHz",
        distance_km=1.5,
        tx_power_dbm=19.0,
        tx_gain_dbi=3.2,
        rx_gain_dbi=3.2,
        tx_cable_loss_db=0.5,
        tx_connector_loss_db=0.0,
        rx_cable_loss_db=0.5,
        rx_connector_loss_db=0.0,
        polarization_loss_db=0.0,
        pointing_loss_db=0.0,
        rx_sensitivity_dbm=-103.0,
    )
    assert lb["fspl_db"] == pytest.approx(103.75, abs=0.2)
    assert lb["link_viable"] is True
    assert lb["link_margin_db"] > 20.0


def test_patterns_all_8_types():
    for pt in ("dipole", "monopole", "yagi", "patch", "helical", "horn", "parabolic_dish", "phased_array"):
        pat = generate_radiation_pattern(pt, {"frequency": 2450.0, "frequency_unit": "MHz"})
        assert pat["pattern_basis"] == "ideal_analytical"
        assert len(pat["e_plane"]["angles_deg"]) == 361
        assert len(pat["pattern_3d"]["x"]) == 37


def test_db_catalog_and_fastapi_endpoints(tmp_path):
    db_file = str(tmp_path / "test.db")
    init_db(db_file)
    assert len(list_antennas("omnidirectional", db_file)) == 10
    assert len(list_antennas("directional", db_file)) == 10
    assert len(list_formula_categories(None, db_file)) == 14
    assert len(list_substrates(db_file)) == 4

    with TestClient(app) as client:
        spa = client.get("/")
        assert spa.status_code == 200 and "AntennaLab Pro" in spa.text
        assert client.get("/api/health").status_code == 200
        assert len(client.get("/api/antennas").json()["items"]) == 20
        assert len(client.get("/api/formulas").json()["categories"]) == 14
        assert len(client.get("/api/substrates").json()["items"]) == 4

        bad = client.post("/api/calculate/antenna", json={"antenna_type": "dipole", "params": {"frequency": -5}})
        assert bad.status_code == 400

        calc = client.post(
            "/api/calculate/antenna",
            json={"antenna_type": "microstrip_patch", "params": {"frequency": 2450, "frequency_unit": "MHz"}, "save_title": "Test 2.45G Patch"},
        )
        assert calc.status_code == 200
        assert "saved_id" in calc.json()

        kicad = client.post("/api/export/kicad", json={"antenna_type": "microstrip_patch", "params": {"frequency": 2450, "frequency_unit": "MHz"}})
        assert kicad.status_code == 200 and "(footprint" in kicad.text

        nec = client.post("/api/export/nec2", json={"antenna_type": "yagi_uda", "params": {"frequency": 433, "frequency_unit": "MHz"}})
        assert nec.status_code == 200 and "GW 1" in nec.text

        oems = client.post("/api/export/openems", json={"antenna_type": "microstrip_patch", "params": {"frequency": 2450, "frequency_unit": "MHz"}})
        assert oems.status_code == 200 and "InitFDTD" in oems.text

        docx_r = client.post("/api/export/docx", json={"antenna_type": "half_wave_dipole", "frequency": 433, "frequency_unit": "MHz"})
        assert docx_r.status_code == 200 and docx_r.content[:2] == b"PK"

        pdf_r = client.post("/api/export/pdf", json={"antenna_type": "half_wave_dipole", "frequency": 433, "frequency_unit": "MHz"})
        assert pdf_r.status_code == 200 and pdf_r.content[:4] == b"%PDF"


def test_l_network_exactness_all_regimes():
    """Verify every L-network solution transforms Z_L to exactly Z0 + j0 across R_L > Z0 and R_L <= Z0."""
    for r_load, x_load in ((73.13, 42.5), (100.0, 20.0), (150.0, -60.0), (25.0, -10.0), (30.0, 40.0), (50.0, 25.0)):
        res = calculate_impedance_matching(r_load=r_load, x_load=x_load, z0=50.0, freq_value=2450.0, freq_unit="MHz")
        z_l = complex(r_load, x_load)
        assert len(res["l_network_solutions"]) >= 1
        for sol in res["l_network_solutions"]:
            b = sol["shunt_susceptance_s"]
            x = sol["series_reactance_ohm"]
            if "Shunt at Load" in sol["topology"]:
                z_in = (1.0 / ((1.0 / z_l) + 1j * b)) + 1j * x
            else:
                z_in = 1.0 / ((1.0 / (z_l + 1j * x)) + 1j * b)
            assert abs(z_in - 50.0) < 0.05, f"L-network failed for {z_l} [{sol['topology']}]: Z_in={z_in}"


def test_yagi_h_plane_and_patch_feedline_synthesis():
    yagi = generate_radiation_pattern("yagi", {"frequency": 2450.0, "frequency_unit": "MHz", "num_directors": 4})
    assert max(yagi["h_plane"]["norm_db"]) == pytest.approx(0.0, abs=0.01)

    ex14 = calculate_antenna(
        "microstrip_patch",
        {"frequency": 10.0, "frequency_unit": "GHz", "er": 2.2, "substrate_thickness_mm": 1.588, "loss_tangent": 0.0009},
    )
    assert ex14["dimensions"]["patch_width_W"]["mm"] == pytest.approx(11.85, abs=0.05)
    assert ex14["dimensions"]["patch_length_L"]["mm"] == pytest.approx(9.053, abs=0.05)

    fr4 = calculate_antenna(
        "microstrip_patch",
        {"frequency": 2450.0, "frequency_unit": "MHz", "er": 4.4, "substrate_thickness_mm": 1.6, "loss_tangent": 0.02},
    )
    assert fr4["dimensions"]["feedline_width_w0"]["mm"] == pytest.approx(3.06, abs=0.1)

    lb = calculate_link_budget(
        freq_value=2450.0, freq_unit="MHz", distance_km=1.0, tx_power_dbm=19.0, tx_gain_dbi=3.2, rx_gain_dbi=3.2
    )
    assert lb["fresnel_r1_mid_m"] == pytest.approx(0.5 * math.sqrt(0.122364 * 1000.0), abs=0.1)
    assert lb["prop_delay_us"] == pytest.approx(1000.0 / 299792458.0 * 1e6, abs=0.01)

