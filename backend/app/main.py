"""FastAPI Application for Antenna Engineering Platform."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.core.constants import to_hz, wave_fundamentals
from app.data.materials_and_learning import LEARNING_MODULE
from app.db.database import (
    get_antenna,
    init_db,
    list_antennas,
    list_formula_categories,
    list_saved_designs,
    list_substrates,
    save_design,
)
from app.engines.antennas import calculate_antenna
from app.engines.exporters import (
    generate_docx_report,
    generate_kicad_footprint,
    generate_nec2_deck,
    generate_openems_script,
    generate_pdf_report,
)
from app.engines.patterns import generate_radiation_pattern
from app.engines.rf_and_matching import (
    calculate_bandwidth_and_polarization,
    calculate_impedance_matching,
    calculate_link_budget,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AntennaLab Pro API",
    version="1.0.0",
    description="Antenna Engineering Reference, Formula Engine, Calculators, Patterns & Reports",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AntennaCalcRequest(BaseModel):
    antenna_type: str
    params: dict[str, Any] = Field(default_factory=dict)
    save_title: str | None = None


class PatternRequest(BaseModel):
    antenna_type: str
    params: dict[str, Any] = Field(default_factory=dict)


class MatchingRequest(BaseModel):
    r_load: float = 73.13
    x_load: float = 42.5
    z0: float = 50.0
    frequency: float = 2400.0
    frequency_unit: str = "MHz"
    tx_power_w: float = 1.0


class BandwidthPolRequest(BaseModel):
    f_low_mhz: float = 2400.0
    f_high_mhz: float = 2483.5
    tilt_mismatch_deg: float = 0.0
    axial_ratio_tx_db: float = 30.0
    axial_ratio_rx_db: float = 30.0


class LinkBudgetRequest(BaseModel):
    frequency: float = 2450.0
    frequency_unit: str = "MHz"
    distance_km: float = 1.5
    tx_power_dbm: float = 19.0
    tx_gain_dbi: float = 3.2
    rx_gain_dbi: float = 3.2
    tx_cable_loss_db: float = 0.5
    tx_connector_loss_db: float = 0.2
    rx_cable_loss_db: float = 0.5
    rx_connector_loss_db: float = 0.2
    polarization_loss_db: float = 0.3
    pointing_loss_db: float = 0.2
    misc_fade_margin_db: float = 0.0
    rx_sensitivity_dbm: float = -103.0


class ReportExportRequest(BaseModel):
    title: str = "Antenna Engineering Design & Formula Report"
    author: str = "RF Engineering User"
    antenna_type: str = "microstrip_patch"
    frequency: float = 2450.0
    frequency_unit: str = "MHz"
    params: dict[str, Any] = Field(default_factory=dict)
    distance_km: float = 1.5
    tx_power_dbm: float = 19.0
    rx_gain_dbi: float = 3.2
    rx_sensitivity_dbm: float = -103.0


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "AntennaLab Pro"}


@app.get("/api/wave")
def get_wave_fundamentals(frequency: float = 2450.0, unit: str = "MHz"):
    try:
        return wave_fundamentals(to_hz(frequency, unit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/antennas")
def api_list_antennas(category: str | None = None):
    return {"items": list_antennas(category=category)}


@app.get("/api/antennas/{antenna_id}")
def api_get_antenna(antenna_id: str):
    item = get_antenna(antenna_id)
    if not item:
        raise HTTPException(status_code=404, detail="Antenna not found")
    return item


@app.get("/api/formulas")
def api_list_formulas(q: str | None = Query(default=None)):
    return {"categories": list_formula_categories(query=q)}


@app.get("/api/substrates")
def api_list_substrates():
    return {"items": list_substrates()}


@app.get("/api/learning")
def api_get_learning():
    return LEARNING_MODULE


@app.get("/api/designs")
def api_list_designs():
    return {"items": list_saved_designs()}


@app.post("/api/calculate/antenna")
def api_calc_antenna(req: AntennaCalcRequest):
    try:
        result = calculate_antenna(req.antenna_type, req.params)
        if req.save_title:
            design_id = save_design(
                req.save_title,
                req.antenna_type,
                result["wave"]["frequency_hz"],
                req.params,
                result,
            )
            result["saved_id"] = design_id
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/calculate/pattern")
def api_calc_pattern(req: PatternRequest):
    try:
        return generate_radiation_pattern(req.antenna_type, req.params)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/calculate/matching")
def api_calc_matching(req: MatchingRequest):
    try:
        return calculate_impedance_matching(
            r_load=req.r_load,
            x_load=req.x_load,
            z0=req.z0,
            freq_value=req.frequency,
            freq_unit=req.frequency_unit,
            tx_power_w=req.tx_power_w,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/calculate/bandwidth-polarization")
def api_calc_bw_pol(req: BandwidthPolRequest):
    try:
        return calculate_bandwidth_and_polarization(
            f_low_mhz=req.f_low_mhz,
            f_high_mhz=req.f_high_mhz,
            tilt_mismatch_deg=req.tilt_mismatch_deg,
            axial_ratio_tx_db=req.axial_ratio_tx_db,
            axial_ratio_rx_db=req.axial_ratio_rx_db,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/calculate/link-budget")
def api_calc_link_budget(req: LinkBudgetRequest):
    try:
        return calculate_link_budget(
            freq_value=req.frequency,
            freq_unit=req.frequency_unit,
            distance_km=req.distance_km,
            tx_power_dbm=req.tx_power_dbm,
            tx_gain_dbi=req.tx_gain_dbi,
            rx_gain_dbi=req.rx_gain_dbi,
            tx_cable_loss_db=req.tx_cable_loss_db,
            tx_connector_loss_db=req.tx_connector_loss_db,
            rx_cable_loss_db=req.rx_cable_loss_db,
            rx_connector_loss_db=req.rx_connector_loss_db,
            polarization_loss_db=req.polarization_loss_db,
            pointing_loss_db=req.pointing_loss_db,
            misc_fade_margin_db=req.misc_fade_margin_db,
            rx_sensitivity_dbm=req.rx_sensitivity_dbm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/kicad")
def api_export_kicad(req: AntennaCalcRequest):
    try:
        res = calculate_antenna(req.antenna_type, req.params)
        content = generate_kicad_footprint(res)
        return Response(
            content=content,
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename="{req.antenna_type}.kicad_mod"'},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/nec2")
def api_export_nec2(req: AntennaCalcRequest):
    try:
        res = calculate_antenna(req.antenna_type, req.params)
        content = generate_nec2_deck(res)
        return Response(
            content=content,
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename="{req.antenna_type}.nec"'},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/openems")
def api_export_openems(req: AntennaCalcRequest):
    try:
        res = calculate_antenna(req.antenna_type, req.params)
        content = generate_openems_script(res)
        return Response(
            content=content,
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename="{req.antenna_type}_openems.m"'},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/docx")
def api_export_docx(req: ReportExportRequest):
    try:
        data = generate_docx_report(req.model_dump())
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="AntennaLab_Pro_Report.docx"'},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export/pdf")
def api_export_pdf(req: ReportExportRequest):
    try:
        data = generate_pdf_report(req.model_dump())
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="AntennaLab_Pro_Report.pdf"'},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Serve built React frontend if available
_DIST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
if os.path.isdir(_DIST_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(_DIST_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        index_file = os.path.join(_DIST_DIR, "index.html")
        return FileResponse(index_file)
