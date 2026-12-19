import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api } from "../api/client";
import { AntennaDiagram } from "../components/AntennaDiagram";
import type { SubstrateMaterial } from "../types/antenna";

interface PcbDesignViewProps {
  substrates: SubstrateMaterial[];
}

export const PcbDesignView: React.FC<PcbDesignViewProps> = ({ substrates }) => {
  const [subId, setSubId] = useState("rogers_ro4003c");
  const [patchMode, setPatchMode] = useState<"rectangular" | "circular" | "array">("rectangular");
  const [freqMhz, setFreqMhz] = useState(2450);
  const [er, setEr] = useState(3.55);
  const [tanD, setTanD] = useState(0.0027);
  const [hMm, setHMm] = useState(0.813);
  const [rowsM, setRowsM] = useState(2);
  const [colsN, setColsN] = useState(2);
  const [res, setRes] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const selectedSub = substrates.find((s) => s.id === subId);

  const handleSelectSubstrate = (id: string) => {
    setSubId(id);
    const found = substrates.find((s) => s.id === id);
    if (found) {
      setEr(found.er_nominal);
      setTanD(found.loss_tangent);
      setHMm(found.default_thickness_mm);
    }
  };

  const buildPayload = () => {
    if (patchMode === "array") {
      return {
        antenna_type: "microstrip_array",
        params: {
          frequency: freqMhz,
          frequency_unit: "MHz",
          er,
          loss_tangent: tanD,
          substrate_thickness_mm: hMm,
          rows_M: rowsM,
          cols_N: colsN,
        },
      };
    }
    return {
      antenna_type: "microstrip_patch",
      params: {
        frequency: freqMhz,
        frequency_unit: "MHz",
        patch_shape: patchMode,
        er,
        loss_tangent: tanD,
        substrate_thickness_mm: hMm,
      },
    };
  };

  useEffect(() => {
    const run = async () => {
      if (!Number.isFinite(freqMhz) || freqMhz <= 0 || !Number.isFinite(er) || er < 1 || !Number.isFinite(hMm) || hMm <= 0) {
        setError("Frequency, substrate εr (≥1), and thickness h must be valid positive values.");
        return;
      }
      setError(null);
      try {
        const p = buildPayload();
        setRes(await api.calcAntenna(p.antenna_type, p.params));
      } catch (e: any) {
        setError(e.message || "Failed to calculate PCB patch.");
      }
    };
    void run();
  }, [patchMode, freqMhz, er, tanD, hMm, rowsM, colsN]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-navy-800">PCB Microstrip Antenna Design & Substrate Studio</h2>
        <p className="text-sm text-slate-600">
          Datasheet dielectric database (editable per board lot/frequency), SciPy numerical edge conductance, synthesized 50 Ω feedline width, KiCad footprint export, and openEMS script export.
        </p>
      </div>

      {error && <div className="rounded-xl border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</div>}

      {/* Substrate Reference Table */}
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-navy-800">Datasheet Substrate Database</h3>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              <th className="py-2">Material</th>
              <th className="py-2">Nominal εr (Range)</th>
              <th className="py-2">tan(δ)</th>
              <th className="py-2">Thicknesses (mm)</th>
              <th className="py-2">Copper</th>
              <th className="py-2">Characteristics</th>
            </tr>
          </thead>
          <tbody>
            {substrates.map((s) => (
              <tr
                key={s.id}
                onClick={() => handleSelectSubstrate(s.id)}
                className={`cursor-pointer border-b border-slate-100 hover:bg-teal-50/40 ${subId === s.id ? "bg-teal-50 font-semibold" : ""}`}
              >
                <td className="py-2 text-navy-800">{s.name}</td>
                <td className="py-2">{s.er_nominal} <span className="text-slate-500 font-normal">({s.er_range})</span></td>
                <td className="py-2 font-mono">{s.loss_tangent}</td>
                <td className="py-2">{s.thickness_options_mm.join(", ")}</td>
                <td className="py-2">{s.copper_oz}</td>
                <td className="py-2 font-normal text-slate-600">{s.characteristics}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-4">
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Patch Configuration</label>
            <select value={patchMode} onChange={(e) => setPatchMode(e.target.value as any)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value="rectangular">Rectangular Patch (Inset Feed)</option>
              <option value="circular">Circular Patch (TM110)</option>
              <option value="array">M × N Microstrip Patch Array</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Substrate Preset</label>
            <select value={subId} onChange={(e) => handleSelectSubstrate(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
              {substrates.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Freq (MHz)</label>
              <input type="number" value={freqMhz} onChange={(e) => setFreqMhz(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Editable εr</label>
              <input type="number" step="0.01" value={er} onChange={(e) => setEr(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Height h (mm)</label>
              <input type="number" step="0.01" value={hMm} onChange={(e) => setHMm(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Loss tan(δ)</label>
              <input type="number" step="0.0001" value={tanD} onChange={(e) => setTanD(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
            </div>
          </div>
          {patchMode === "array" && (
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-xs font-bold uppercase text-slate-600">Rows (M)</label>
                <input type="number" min={1} max={16} value={rowsM} onChange={(e) => setRowsM(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
              </div>
              <div>
                <label className="text-xs font-bold uppercase text-slate-600">Cols (N)</label>
                <input type="number" min={1} max={16} value={colsN} onChange={(e) => setColsN(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
              </div>
            </div>
          )}

          {selectedSub && freqMhz / 1000 > selectedSub.freq_limit_ghz && (
            <div className="rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-xs text-amber-900">
              Warning: {freqMhz} MHz exceeds recommended {selectedSub.freq_limit_ghz} GHz limit for {selectedSub.name}.
            </div>
          )}

          <div className="flex justify-center pt-1">
            <AntennaDiagram typeId={patchMode === "array" ? "microstrip_array" : "microstrip_patch"} />
          </div>

          <div className="grid grid-cols-2 gap-2 pt-2">
            <button
              onClick={() => {
                const p = buildPayload();
                void api.exportKicad(p.antenna_type, p.params);
              }}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navy-800 px-3 py-2 text-xs font-semibold text-white hover:bg-navy-700"
            >
              <Download className="h-3.5 w-3.5" /> KiCad .kicad_mod
            </button>
            <button
              onClick={() => {
                const p = buildPayload();
                void api.exportOpenEms(p.antenna_type, p.params);
              }}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
            >
              <Download className="h-3.5 w-3.5" /> openEMS .m
            </button>
          </div>
        </div>

        <div className="space-y-4 lg:col-span-8">
          {res && (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">{res.performance.array_gain_dbi !== undefined ? "Array Gain" : "IEEE Gain"}</div>
                  <div className="mt-1 text-lg font-bold text-teal-700">
                    {res.performance.array_gain_dbi ?? res.performance.gain_ieee_dbi} dBi
                  </div>
                  {res.performance.element_gain_dbi !== undefined && (
                    <div className="text-[11px] text-slate-500">Element: {res.performance.element_gain_dbi} dBi</div>
                  )}
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">VSWR&lt;2 Bandwidth</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{res.performance.fractional_bandwidth_pct}%</div>
                  <div className="text-[11px] text-slate-500">{res.performance.bandwidth_mhz} MHz</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Rad Efficiency</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{res.performance.radiation_efficiency_pct}%</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Edge R_in / 50Ω w₀</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{res.performance.edge_input_impedance_ohm ?? 50} Ω</div>
                  <div className="text-[11px] text-slate-500">
                    {res.performance.feedline_50ohm_width_mm ? `w₀ = ${res.performance.feedline_50ohm_width_mm} mm` : "TM110 mode"}
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-bold uppercase text-navy-800">PCB Geometry & Ground Plane</h3>
                <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {Object.entries(res.dimensions).map(([k, v]: [string, any]) => (
                    <div key={k} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                      <span className="font-medium text-slate-600">{k.replace(/_/g, " ")}</span>
                      <span className="font-mono font-bold text-navy-800">
                        {v && typeof v === "object" && "mm" in v ? `${v.mm} mm (${v.cm} cm)` : String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-bold uppercase text-navy-800">Transmission-Line & Numerical Solver Steps</h3>
                <ul className="mt-2 space-y-1 text-xs font-mono text-slate-700">
                  {res.formula_steps.map((s: string, i: number) => <li key={i}>{s}</li>)}
                </ul>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
