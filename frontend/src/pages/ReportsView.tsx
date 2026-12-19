import React, { useState } from "react";
import { Download, FileText } from "lucide-react";
import { api } from "../api/client";
import type { AntennaDoc, FreqUnit } from "../types/antenna";

interface ReportsViewProps {
  antennas: AntennaDoc[];
}

const REPORT_SECTIONS = [
  "1. Cover page", "2. Abstract", "3. Introduction to antenna engineering", "4. Antenna classification",
  "5. Omnidirectional antennas", "6. Directional antennas", "7. Antenna working principles",
  "8. Complete mathematical formulas", "9. Formula derivations", "10. Antenna design calculations",
  "11. Radiation patterns (embedded plot)", "12. Impedance matching", "13. RF link budget",
  "14. Simulation methodology", "15. Results and discussion", "16. Applications",
  "17. Advantages and limitations", "18. Conclusion", "19. References",
];

export const ReportsView: React.FC<ReportsViewProps> = ({ antennas }) => {
  const [title, setTitle] = useState("VAYU / SkyLink 2.45 GHz Antenna Engineering Design Report");
  const [author, setAuthor] = useState("RF & Antenna Engineering Lead");
  const [antennaType, setAntennaType] = useState("microstrip_patch");
  const [freq, setFreq] = useState(2450);
  const [unit, setUnit] = useState<FreqUnit>("MHz");
  const [distanceKm, setDistanceKm] = useState(1.5);
  const [txPowerDbm, setTxPowerDbm] = useState(19);
  const [busy, setBusy] = useState<string | null>(null);

  const payload = {
    title,
    author,
    antenna_type: antennaType,
    frequency: freq,
    frequency_unit: unit,
    distance_km: distanceKm,
    tx_power_dbm: txPowerDbm,
  };

  const runExport = async (kind: "docx" | "pdf" | "kicad" | "nec2" | "openems") => {
    setBusy(kind);
    try {
      if (kind === "docx") await api.exportDocx(payload);
      if (kind === "pdf") await api.exportPdf(payload);
      if (kind === "kicad") await api.exportKicad(antennaType, { frequency: freq, frequency_unit: unit });
      if (kind === "nec2") await api.exportNec2(antennaType, { frequency: freq, frequency_unit: unit });
      if (kind === "openems") await api.exportOpenEms(antennaType, { frequency: freq, frequency_unit: unit });
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-navy-800">Technical Documentation & Engineering Report Generator</h2>
        <p className="text-sm text-slate-600">
          Generates complete 19-section Word (.docx) and PDF engineering reports with embedded E/H-plane radiation patterns, formula tables, substrate tables, and solver exports.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-6">
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Report Title</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Author / Organization</label>
            <input value={author} onChange={(e) => setAuthor(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Primary Antenna Design</label>
            <select value={antennaType} onChange={(e) => setAntennaType(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
              {antennas.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Frequency</label>
              <input type="number" value={freq} onChange={(e) => setFreq(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Unit</label>
              <select value={unit} onChange={(e) => setUnit(e.target.value as FreqUnit)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                <option value="Hz">Hz</option><option value="kHz">kHz</option><option value="MHz">MHz</option><option value="GHz">GHz</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Link Range (km)</label>
              <input type="number" step="0.1" value={distanceKm} onChange={(e) => setDistanceKm(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">TX Power (dBm)</label>
              <input type="number" step="0.5" value={txPowerDbm} onChange={(e) => setTxPowerDbm(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2">
            <button
              onClick={() => void runExport("docx")}
              disabled={busy !== null}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-navy-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-700 disabled:opacity-50"
            >
              <FileText className="h-4 w-4" /> {busy === "docx" ? "Building DOCX..." : "Download DOCX Report"}
            </button>
            <button
              onClick={() => void runExport("pdf")}
              disabled={busy !== null}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
            >
              <Download className="h-4 w-4" /> {busy === "pdf" ? "Building PDF..." : "Download PDF Report"}
            </button>
          </div>
          <div className="grid grid-cols-3 gap-2">
            <button onClick={() => void runExport("kicad")} className="rounded-lg border border-slate-300 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">KiCad Footprint</button>
            <button onClick={() => void runExport("nec2")} className="rounded-lg border border-slate-300 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">NEC-2 Deck</button>
            <button onClick={() => void runExport("openems")} className="rounded-lg border border-slate-300 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">openEMS Script</button>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-6">
          <h3 className="text-sm font-bold uppercase tracking-wider text-navy-800">Included 19-Section Report Outline</h3>
          <div className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {REPORT_SECTIONS.map((s) => (
              <div key={s} className="rounded bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700">{s}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
