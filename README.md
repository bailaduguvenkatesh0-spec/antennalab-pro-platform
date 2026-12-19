# AntennaLab Pro — Antenna Engineering Formula, Design & Calculation Platform

A full-stack RF & Antenna Engineering reference book, KaTeX formula engine, interactive NumPy/SciPy design calculator, Plotly 2D/3D radiation pattern visualizer, PCB substrate studio, ECE learning centre, and automated DOCX/PDF/KiCad/NEC-2/openEMS export platform.

## Architecture

- **Backend (`backend/`):** Python 3.14 + FastAPI + NumPy + SciPy + SQLite + `python-docx` + `reportlab` + `matplotlib`
- **Frontend (`frontend/`):** React 18 + TypeScript + Vite + Tailwind CSS + Plotly.js + KaTeX + Lucide Icons

## Quick Setup & Run

### 1. Backend
```powershell
cd ANTENNA_PLATFORM\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend
```powershell
cd ANTENNA_PLATFORM\frontend
npm install
npm run build
npm run dev
```

When built (`frontend/dist/`), the FastAPI server on port `8000` automatically serves both `/api/*` and the production SPA.

## Engineering Scope & Disclaimers

- All analytical calculators use dimensionally consistent SI equations and explicitly distinguish ideal analytical/empirical approximations from full-wave EM simulations.
- Radiation patterns are **ideal analytical far-field patterns**; use the built-in **NEC-2 (`.nec`)** and **openEMS (`.m`)** export generators for full-wave Method-of-Moments or 3D FDTD verification.
- PCB substrates (FR4, Rogers RO4003C, RO4350B, RT/duroid 5880) provide datasheet nominal values and allow user editing for specific resin/glass weaves and frequencies.
