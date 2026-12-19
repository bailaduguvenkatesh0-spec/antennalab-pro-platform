import React, { useState } from "react";
import { ArrowRight, BookOpen, Calculator, Layers, Radio } from "lucide-react";
import type { AntennaDoc, NavSection } from "../types/antenna";

interface DashboardViewProps {
  antennas: AntennaDoc[];
  formulaCount: number;
  savedDesigns: any[];
  onNavigate: (sec: NavSection, antennaId?: string) => void;
}

const WORKFLOW_STEPS = [
  "1. Select antenna topology",
  "2. Enter operating frequency",
  "3. Choose substrate or conductor",
  "4. Tune geometry parameters",
  "5. Compute initial dimensions",
  "6. Inspect schematic geometry",
  "7. Review formula substitutions",
  "8. Visualize 2D/3D pattern",
  "9. Evaluate impedance & VSWR",
  "10. Export DOCX / PDF / KiCad",
];

export const DashboardView: React.FC<DashboardViewProps> = ({
  antennas,
  formulaCount,
  savedDesigns,
  onNavigate,
}) => {
  const [quickFreq, setQuickFreq] = useState(2450);
  const lamMm = quickFreq > 0 ? (299792458 / (quickFreq * 1e6)) * 1000 : 0;

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-gradient-to-r from-navy-900 via-navy-800 to-navy-700 p-6 text-white shadow-md">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <span className="rounded-full bg-teal-500/20 px-3 py-1 text-xs font-semibold text-teal-300">
              RF & Antenna Engineering Workbench
            </span>
            <h1 className="mt-2 text-2xl font-bold sm:text-3xl">AntennaLab Pro</h1>
            <p className="mt-1 max-w-2xl text-sm text-slate-200">
              Complete antenna reference book, KaTeX formula engine, NumPy/SciPy dimension & matching calculators, Plotly 2D/3D patterns, PCB substrate studio, and automated DOCX/PDF engineering reports.
            </p>
          </div>
          <div className="rounded-xl bg-white/10 p-4 backdrop-blur">
            <div className="text-xs text-teal-300">Quick Wavelength (MHz → λ)</div>
            <div className="mt-1 flex items-center gap-2">
              <input
                type="number"
                value={quickFreq}
                onChange={(e) => setQuickFreq(Number(e.target.value))}
                className="w-24 rounded bg-white/90 px-2 py-1 text-sm font-bold text-navy-900"
              />
              <span className="text-sm font-mono">→ λ = {lamMm.toFixed(2)} mm</span>
            </div>
            <div className="mt-1 text-[11px] text-slate-300">λ/2 = {(lamMm / 2).toFixed(2)} mm | λ/4 = {(lamMm / 4).toFixed(2)} mm</div>
          </div>
        </div>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <button onClick={() => onNavigate("library")} className="rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm hover:border-teal-500">
          <BookOpen className="h-5 w-5 text-teal-600" />
          <div className="mt-2 text-2xl font-bold text-navy-800">{antennas.length}</div>
          <div className="text-xs text-slate-600">10 Omni + 10 Directional Topologies</div>
        </button>
        <button onClick={() => onNavigate("formulas")} className="rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm hover:border-teal-500">
          <Layers className="h-5 w-5 text-teal-600" />
          <div className="mt-2 text-2xl font-bold text-navy-800">{formulaCount}</div>
          <div className="text-xs text-slate-600">Verified Equations (14 Categories)</div>
        </button>
        <button onClick={() => onNavigate("calculator")} className="rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm hover:border-teal-500">
          <Calculator className="h-5 w-5 text-teal-600" />
          <div className="mt-2 text-2xl font-bold text-navy-800">20</div>
          <div className="text-xs text-slate-600">Live Antenna + Matching Calculators</div>
        </button>
        <button onClick={() => onNavigate("patterns")} className="rounded-2xl border border-slate-200 bg-white p-4 text-left shadow-sm hover:border-teal-500">
          <Radio className="h-5 w-5 text-teal-600" />
          <div className="mt-2 text-2xl font-bold text-navy-800">2D & 3D</div>
          <div className="text-xs text-slate-600">Plotly E/H-Plane & Surface Lobes</div>
        </button>
      </div>

      {/* 10-Step Guided Design Workflow */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-navy-800">10-Step Guided Antenna Design Workflow</h3>
          <button
            onClick={() => onNavigate("calculator", "microstrip_patch")}
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline"
          >
            Start Design Wizard <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
          {WORKFLOW_STEPS.map((st, idx) => (
            <button
              key={st}
              onClick={() =>
                onNavigate(
                  idx === 0 ? "library" : idx === 2 ? "pcb_design" : idx === 7 ? "patterns" : idx === 9 ? "reports" : "calculator"
                )
              }
              className="rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-left text-xs font-medium text-navy-800 hover:border-teal-500 hover:bg-teal-50"
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {/* Recent Saved Designs */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-base font-bold text-navy-800">Saved SQLite Engineering Designs</h3>
        {savedDesigns.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">No saved designs yet. Open Antenna Calculator and click Save to persist a design.</p>
        ) : (
          <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
            {savedDesigns.slice(0, 6).map((d) => (
              <div key={d.id} className="rounded-xl border border-slate-200 p-3 text-xs">
                <div className="font-bold text-navy-800">{d.title}</div>
                <div className="text-slate-600">{d.antenna_type} @ {(d.frequency_hz / 1e6).toFixed(2)} MHz</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

interface SettingsViewProps {
  defaultZ0: number;
  setDefaultZ0: (v: number) => void;
  apiStatus: string;
}

export const SettingsView: React.FC<SettingsViewProps> = ({ defaultZ0, setDefaultZ0, apiStatus }) => (
  <div className="space-y-6">
    <div>
      <h2 className="text-2xl font-bold text-navy-800">Platform Settings & Engineering Defaults</h2>
      <p className="text-sm text-slate-600">Configure reference characteristic impedance and verify backend solver health.</p>
    </div>
    <div className="max-w-xl space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div>
        <label className="text-xs font-bold uppercase text-slate-600">Default System Impedance Z₀ (Ω)</label>
        <select value={defaultZ0} onChange={(e) => setDefaultZ0(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
          <option value={50}>50 Ω (Standard RF / Telemetry / Coax)</option>
          <option value={75}>75 Ω (Broadcast / CATV / Dipole Native)</option>
        </select>
      </div>
      <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
        <strong>FastAPI + NumPy/SciPy Backend Status:</strong> {apiStatus}
      </div>
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        <strong>Epistemic Note:</strong> Analytical models & 2D/3D patterns are closed-form / numerical approximations. Always export NEC-2 or openEMS scripts for full-wave EM verification prior to fabrication.
      </div>
    </div>
  </div>
);
