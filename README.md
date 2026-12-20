# AntennaLab Pro — Antenna Engineering Formula, Design & Calculation Platform

A full-stack RF & Antenna Engineering reference book, KaTeX formula engine, interactive NumPy/SciPy design calculator, Plotly 2D/3D radiation pattern visualizer, PCB substrate studio, ECE learning centre, and automated DOCX/PDF/KiCad/NEC-2/openEMS export platform.

- **GitHub Repository:** https://github.com/bailaduguvenkatesh0-spec/antennalab-pro-platform
- **Live Vercel App:** https://antennalab-pro-platform.vercel.app *(Vercel Authentication protected)*
- **Complete Formula & Design Handbook:** [ANTENNA_ENGINEERING_COMPLETE_HANDBOOK.docx](ANTENNA_ENGINEERING_COMPLETE_HANDBOOK.docx)

## Architecture

- **Backend (`backend/`):** Python 3.14 + FastAPI + NumPy + SciPy + SQLite + `python-docx` + `reportlab` + `matplotlib`
- **Frontend (`frontend/`):** React 18 + TypeScript + Vite + Tailwind CSS + Plotly.js + KaTeX + Lucide Icons
- **Deployment (`vercel.json`):** Vercel Services (Beta) routing `/api/*` to FastAPI (`backend/app/main.py`) and `/*` to the Vite React SPA (`frontend/`)

## Platform Screenshots

All screenshots below were captured directly from the live running FastAPI + React application (`docs/screenshots/`).

### 1. Dashboard & Theme Modes
| Dashboard (Light Theme) | Dashboard (Dark Theme) |
| :---: | :---: |
| ![Dashboard](docs/screenshots/01-dashboard.png) | ![Dashboard Dark Mode](docs/screenshots/14-dashboard-dark-mode.png) |

### 2. Antenna Engineering Library (20 Topologies)
| Complete Antenna Library | Omnidirectional Antennas | Directional Antennas |
| :---: | :---: | :---: |
| ![Antenna Library](docs/screenshots/02-antenna-library.png) | ![Omnidirectional Antennas](docs/screenshots/03-omnidirectional-antennas.png) | ![Directional Antennas](docs/screenshots/04-directional-antennas.png) |

### 3. Formula Library & Interactive Antenna Calculator
| KaTeX Formula Library (14 Categories) | Interactive Antenna & Impedance Calculator |
| :---: | :---: |
| ![Formula Library](docs/screenshots/05-formula-library.png) | ![Antenna Calculator](docs/screenshots/06-antenna-calculator.png) |

### 4. Radiation Pattern Visualizer (2D Polar, Cartesian & 3D Lobe)
| Half-Wave Dipole (2D Polar + 3D Surface) | Phased Array (Beam Steering & Side Lobes) |
| :---: | :---: |
| ![Radiation Pattern 2D](docs/screenshots/07-radiation-pattern-2d.png) | ![Radiation Pattern 3D](docs/screenshots/08-radiation-pattern-3d.png) |

### 5. RF Link Budget & PCB Microstrip Antenna Studio
| RF Communication & Friis Link-Budget Calculator | PCB Microstrip Antenna & Substrate Studio |
| :---: | :---: |
| ![RF Link Budget](docs/screenshots/09-rf-link-budget.png) | ![PCB Antenna Design](docs/screenshots/10-pcb-antenna-design.png) |

### 6. Learning Centre, Automated Reports & Settings
| ECE Learning Centre | 19-Section DOCX/PDF Report Generator | Platform Settings |
| :---: | :---: | :---: |
| ![Learning Centre](docs/screenshots/11-learning-centre.png) | ![Reports Export](docs/screenshots/12-reports-export.png) | ![Settings](docs/screenshots/13-settings.png) |

## Quick Setup & Run

### 1. Backend
```powershell
cd ANTENNA_PLATFORM\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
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
