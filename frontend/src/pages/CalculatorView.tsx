import React, { useEffect, useState } from "react";
import { Download, Save } from "lucide-react";
import { api } from "../api/client";
import { AntennaDiagram } from "../components/AntennaDiagram";
import { PlotlyChart } from "../components/PlotlyChart";
import { SmithChartSvg } from "../components/SmithChartSvg";
import type { AntennaDoc, FreqUnit } from "../types/antenna";

interface CalculatorViewProps {
  antennas: AntennaDoc[];
  initialAntennaId: string;
  defaultZ0: number;
}

const PRESETS = [
  { label: "433 MHz", val: 433, unit: "MHz" as FreqUnit },
  { label: "868 MHz", val: 868, unit: "MHz" as FreqUnit },
  { label: "915 MHz", val: 915, unit: "MHz" as FreqUnit },
  { label: "1.2 GHz", val: 1.2, unit: "GHz" as FreqUnit },
  { label: "2.45 GHz", val: 2.45, unit: "GHz" as FreqUnit },
  { label: "5.8 GHz", val: 5.8, unit: "GHz" as FreqUnit },
];

export const CalculatorView: React.FC<CalculatorViewProps> = ({ antennas, initialAntennaId, defaultZ0 }) => {
  const [antennaType, setAntennaType] = useState(initialAntennaId || "half_wave_dipole");
  const [freq, setFreq] = useState(2450);
  const [unit, setUnit] = useState<FreqUnit>("MHz");
  const [z0, setZ0] = useState(defaultZ0);
  const [wireDia, setWireDia] = useState(2.0);
  const [numDirs, setNumDirs] = useState(4);
  const [dishDia, setDishDia] = useState(1.2);
  const [numTurns, setNumTurns] = useState(8);
  const [numElem, setNumElem] = useState(8);
  const [steerDeg, setSteerDeg] = useState(0);
  const [saveTitle, setSaveTitle] = useState("");
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  // Impedance Matching tool state
  const [rLoad, setRLoad] = useState(73.13);
  const [xLoad, setXLoad] = useState(42.5);
  const [matchRes, setMatchRes] = useState<any>(null);

  useEffect(() => {
    if (initialAntennaId) setAntennaType(initialAntennaId);
  }, [initialAntennaId]);

  const buildParams = () => ({
    frequency: freq,
    frequency_unit: unit,
    z0_ohm: z0,
    wire_diameter_mm: wireDia,
    num_directors: numDirs,
    dish_diameter_m: dishDia,
    num_turns: numTurns,
    num_elements: numElem,
    steering_angle_deg: steerDeg,
  });

  const runCalculation = async (saveName?: string) => {
    setError(null);
    try {
      const res = await api.calcAntenna(antennaType, buildParams(), saveName);
      setResult(res);
      if (res?.performance) {
        setRLoad(res.performance.impedance_real_ohm ?? 50);
        setXLoad(res.performance.impedance_imag_ohm ?? 0);
        const m = await api.calcMatching({
          r_load: res.performance.impedance_real_ohm ?? 50,
          x_load: res.performance.impedance_imag_ohm ?? 0,
          z0,
          frequency: freq,
          frequency_unit: unit,
        });
        setMatchRes(m);
      }
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    void runCalculation();
  }, [antennaType, freq, unit, z0, wireDia, numDirs, dishDia, numTurns, numElem, steerDeg]);

  const runManualMatching = async () => {
    try {
      setMatchRes(await api.calcMatching({ r_load: rLoad, x_load: xLoad, z0, frequency: freq, frequency_unit: unit }));
    } catch (e: any) {
      setError(e.message);
    }
  };

  const downloadJson = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${antennaType}_${freq}${unit}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-navy-800">Interactive Antenna & Impedance Calculator</h2>
          <p className="text-sm text-slate-600">
            Real-time NumPy/SciPy dimensioning in mm, cm & m, step-by-step substitutions, complex impedance matching, and solver exports.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {PRESETS.map((p) => (
            <button
              key={p.label}
              onClick={() => {
                setFreq(p.val);
                setUnit(p.unit);
              }}
              className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-navy-800 hover:border-teal-600 hover:bg-teal-50"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Inputs */}
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-4">
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Antenna Topology (20 Supported)</label>
            <select
              value={antennaType}
              onChange={(e) => setAntennaType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium focus:border-teal-600 focus:outline-none"
            >
              {antennas.map((a) => (
                <option key={a.id} value={a.id}>
                  [{a.category === "omnidirectional" ? "Omni" : "Dir"}] {a.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div className="col-span-2">
              <label className="text-xs font-bold uppercase text-slate-600">Frequency</label>
              <input
                type="number"
                step="any"
                min="0.001"
                value={freq}
                onChange={(e) => setFreq(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Unit</label>
              <select
                value={unit}
                onChange={(e) => setUnit(e.target.value as FreqUnit)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-2 text-sm"
              >
                <option value="Hz">Hz</option>
                <option value="kHz">kHz</option>
                <option value="MHz">MHz</option>
                <option value="GHz">GHz</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Feed Z0 (Ω)</label>
              <input
                type="number"
                value={z0}
                onChange={(e) => setZ0(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Wire Dia (mm)</label>
              <input
                type="number"
                step="0.1"
                value={wireDia}
                onChange={(e) => setWireDia(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          {antennaType === "yagi_uda" && (
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Directors Count</label>
              <input type="number" min={1} max={20} value={numDirs} onChange={(e) => setNumDirs(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
          )}
          {antennaType === "parabolic_dish" && (
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Dish Diameter D (m)</label>
              <input type="number" step="0.1" min={0.2} value={dishDia} onChange={(e) => setDishDia(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
          )}
          {antennaType === "helical" && (
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Helix Turns (N)</label>
              <input type="number" min={3} max={40} value={numTurns} onChange={(e) => setNumTurns(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
            </div>
          )}
          {(antennaType === "phased_array" || antennaType === "collinear") && (
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-xs font-bold uppercase text-slate-600">Elements (N)</label>
                <input type="number" min={2} max={64} value={numElem} onChange={(e) => setNumElem(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
              </div>
              {antennaType === "phased_array" && (
                <div>
                  <label className="text-xs font-bold uppercase text-slate-600">Steer θ₀ (°)</label>
                  <input type="number" min={-70} max={70} value={steerDeg} onChange={(e) => setSteerDeg(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm" />
                </div>
              )}
            </div>
          )}

          <div className="flex justify-center pt-2">
            <AntennaDiagram typeId={antennaType} />
          </div>

          <div className="space-y-2 border-t border-slate-100 pt-3">
            <div className="flex gap-2">
              <input
                value={saveTitle}
                onChange={(e) => setSaveTitle(e.target.value)}
                placeholder="Design title to save..."
                className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <button
                onClick={() => void runCalculation(saveTitle || `${antennaType}_${freq}${unit}`)}
                className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
              >
                <Save className="h-3.5 w-3.5" /> Save
              </button>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <button onClick={downloadJson} className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 px-2 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">
                <Download className="h-3 w-3" /> JSON
              </button>
              <button onClick={() => void api.exportNec2(antennaType, buildParams())} className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 px-2 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">
                <Download className="h-3 w-3" /> NEC-2
              </button>
              <button onClick={() => void api.exportOpenEms(antennaType, buildParams())} className="inline-flex items-center justify-center gap-1 rounded-lg border border-slate-300 px-2 py-1.5 text-xs font-semibold text-navy-800 hover:bg-slate-50">
                <Download className="h-3 w-3" /> openEMS
              </button>
            </div>
          </div>
        </div>

        {/* Outputs */}
        <div className="space-y-5 lg:col-span-8">
          {error && <div className="rounded-xl border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</div>}
          {result && (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Wavelength λ</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{result.wave.wavelength_mm.toFixed(2)} mm</div>
                  <div className="text-[11px] text-slate-500">{result.wave.wavelength_cm.toFixed(2)} cm / {result.wave.wavelength_m.toFixed(4)} m</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">IEEE Gain</div>
                  <div className="mt-1 text-lg font-bold text-teal-700">{result.performance.gain_ieee_dbi} dBi</div>
                  <div className="text-[11px] text-slate-500">{result.performance.gain_ieee_dbd} dBd | {result.performance.gain_ieee_linear}×</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Impedance / VSWR</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">
                    {result.performance.impedance_real_ohm} + j{result.performance.impedance_imag_ohm} Ω
                  </div>
                  <div className="text-[11px] text-slate-500">VSWR {result.performance.vswr}:1 (RL {result.performance.return_loss_db} dB)</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Total Efficiency</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{result.performance.total_efficiency_pct}%</div>
                  <div className="text-[11px] text-slate-500">Rad {result.performance.radiation_efficiency_pct}% | Realized {result.performance.gain_realized_dbi} dBi</div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-bold uppercase tracking-wider text-navy-800">Calculated Physical Dimensions</h3>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                        <th className="py-2">Parameter</th>
                        <th className="py-2">mm</th>
                        <th className="py-2">cm</th>
                        <th className="py-2">metres / Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(result.dimensions).map(([k, v]: [string, any]) => (
                        <tr key={k} className="border-b border-slate-100">
                          <td className="py-2 font-medium text-slate-800">{k.replace(/_/g, " ")}</td>
                          {v && typeof v === "object" && "mm" in v ? (
                            <>
                              <td className="py-2 font-mono text-navy-800">{v.mm}</td>
                              <td className="py-2 font-mono text-slate-600">{v.cm}</td>
                              <td className="py-2 font-mono text-slate-600">{v.m}</td>
                            </>
                          ) : (
                            <td colSpan={3} className="py-2 font-mono text-navy-800">{String(v)}</td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-bold uppercase tracking-wider text-navy-800">Step-by-Step Formula Substitution</h3>
                <ul className="mt-3 space-y-1.5 text-sm text-slate-700">
                  {result.formula_steps.map((s: string, i: number) => (
                    <li key={i} className="rounded bg-slate-50 px-3 py-1.5 font-mono text-xs">{s}</li>
                  ))}
                </ul>
                {result.assumptions && (
                  <p className="mt-3 text-xs text-amber-700">
                    <strong>Assumptions:</strong> {result.assumptions.join(" ")}
                  </p>
                )}
              </div>

              {/* Complex Impedance Matching Calculator */}
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold uppercase tracking-wider text-navy-800">Complex Impedance & L-Network Matching</h3>
                  <div className="flex items-center gap-2 text-xs">
                    <span>R (Ω):</span>
                    <input type="number" step="0.1" value={rLoad} onChange={(e) => setRLoad(Number(e.target.value))} className="w-20 rounded border border-slate-300 px-2 py-1" />
                    <span>+ jX (Ω):</span>
                    <input type="number" step="0.1" value={xLoad} onChange={(e) => setXLoad(Number(e.target.value))} className="w-20 rounded border border-slate-300 px-2 py-1" />
                    <button onClick={() => void runManualMatching()} className="rounded bg-navy-800 px-2.5 py-1 font-semibold text-white">Match</button>
                  </div>
                </div>
                {matchRes && (
                  <>
                    <div className="mt-3 grid grid-cols-1 gap-4 md:grid-cols-3">
                      <div className="rounded-xl bg-slate-50 p-3 text-xs space-y-1">
                        <div><strong>|Γ|:</strong> {matchRes.reflection_coefficient.magnitude} ∠ {matchRes.reflection_coefficient.phase_deg}°</div>
                        <div><strong>VSWR:</strong> {matchRes.vswr}:1 | <strong>Return Loss:</strong> {matchRes.return_loss_db} dB</div>
                        <div><strong>Mismatch Loss:</strong> {matchRes.mismatch_loss_db} dB ({matchRes.mismatch_efficiency_pct}% delivered)</div>
                        <div><strong>Quarter-Wave Zq:</strong> {matchRes.quarter_wave_transformer.zq_ohm} Ω (air λ/4 = {matchRes.quarter_wave_transformer.physical_length_air_mm} mm)</div>
                      </div>
                      <div className="rounded-xl bg-teal-50/60 p-3 text-xs space-y-1">
                        <div className="font-bold text-teal-800">Analytical L-Network Solutions (Verified):</div>
                        {matchRes.l_network_solutions.map((sol: any, idx: number) => (
                          <div key={idx} className="border-t border-teal-200 pt-1">
                            <div className="font-semibold">{sol.topology}</div>
                            <div>Shunt: {sol.shunt_component.type} ({sol.shunt_component.value_pf ? `${sol.shunt_component.value_pf} pF` : `${sol.shunt_component.value_nh} nH`})</div>
                            <div>Series: {sol.series_component.type} ({sol.series_component.value_nh ? `${sol.series_component.value_nh} nH` : `${sol.series_component.value_pf} pF`})</div>
                          </div>
                        ))}
                      </div>
                      <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-2">
                        <SmithChartSvg
                          gammaRe={matchRes.reflection_coefficient.real}
                          gammaIm={matchRes.reflection_coefficient.imag}
                          zNormRe={rLoad / Math.max(1, z0)}
                          zNormIm={xLoad / Math.max(1, z0)}
                          vswr={matchRes.vswr}
                        />
                      </div>
                    </div>
                    {(() => {
                      const f0 = freq;
                      const Q = 18;
                      const fArr = Array.from({ length: 81 }, (_, i) => f0 * (0.85 + (0.30 * i) / 80));
                      const s11Arr = fArr.map((f) => {
                        const xEff = xLoad + Q * Math.max(0.5, rLoad) * (f / f0 - f0 / f);
                        const den = Math.hypot(rLoad + z0, xEff);
                        const num = Math.hypot(rLoad - z0, xEff);
                        const g = Math.min(0.9999, Math.max(1e-4, num / Math.max(1e-9, den)));
                        return Number(Math.max(-40, 20 * Math.log10(g)).toFixed(2));
                      });
                      const vswrArr = s11Arr.map((s) => {
                        const g = Math.pow(10, s / 20);
                        return Number(Math.min(8, (1 + g) / Math.max(1e-4, 1 - g)).toFixed(2));
                      });
                      return (
                        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
                          <PlotlyChart
                            className="h-[230px] w-full"
                            data={[
                              { x: fArr, y: s11Arr, type: "scatter", mode: "lines", name: "|S₁₁| (dB)", line: { color: "#6366f1", width: 2.2 } },
                              { x: [fArr[0], fArr[fArr.length - 1]], y: [-10, -10], type: "scatter", mode: "lines", name: "-10 dB", line: { color: "#d97706", dash: "dash" } },
                            ]}
                            layout={{ title: `Estimated S₁₁ Response (Q=${Q})`, xaxis: { title: `Freq (${unit})` }, yaxis: { title: "dB", range: [-40, 0] } }}
                          />
                          <PlotlyChart
                            className="h-[230px] w-full"
                            data={[
                              { x: fArr, y: vswrArr, type: "scatter", mode: "lines", name: "VSWR", line: { color: "#0d9488", width: 2.2 } },
                              { x: [fArr[0], fArr[fArr.length - 1]], y: [2, 2], type: "scatter", mode: "lines", name: "VSWR = 2", line: { color: "#dc2626", dash: "dash" } },
                            ]}
                            layout={{ title: "Estimated VSWR vs Frequency", xaxis: { title: `Freq (${unit})` }, yaxis: { title: "VSWR", range: [1, 8] } }}
                          />
                        </div>
                      );
                    })()}
                  </>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
