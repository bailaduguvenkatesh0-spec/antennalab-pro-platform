import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";

interface PatternViewProps {
  initialType: string;
}

const PATTERN_TYPES = [
  { id: "dipole", label: "Dipole (Half-Wave)" },
  { id: "monopole", label: "Quarter-Wave Monopole" },
  { id: "yagi", label: "Yagi-Uda" },
  { id: "patch", label: "Microstrip Patch" },
  { id: "helical", label: "Helical (Axial Mode)" },
  { id: "horn", label: "Pyramidal Horn" },
  { id: "parabolic_dish", label: "Parabolic Dish" },
  { id: "phased_array", label: "Phased Array" },
];

export const PatternView: React.FC<PatternViewProps> = ({ initialType }) => {
  const mapInit = (t: string) => {
    if (t === "half_wave_dipole") return "dipole";
    if (t === "quarter_wave_monopole") return "monopole";
    if (t === "yagi_uda") return "yagi";
    if (t === "microstrip_patch") return "patch";
    if (PATTERN_TYPES.some((p) => p.id === t)) return t;
    return "dipole";
  };

  const [ptype, setPtype] = useState(mapInit(initialType));
  const [freq, setFreq] = useState(2450);
  const [numDirs, setNumDirs] = useState(4);
  const [numTurns, setNumTurns] = useState(8);
  const [numElem, setNumElem] = useState(8);
  const [spacingLam, setSpacingLam] = useState(0.5);
  const [steerDeg, setSteerDeg] = useState(20);
  const [dishDia, setDishDia] = useState(0.6);
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setPtype(mapInit(initialType));
  }, [initialType]);

  useEffect(() => {
    const load = async () => {
      if (!Number.isFinite(freq) || freq <= 0) {
        setError("Frequency must be a positive number.");
        return;
      }
      setError(null);
      try {
        const res = await api.calcPattern(ptype, {
          frequency: freq,
          frequency_unit: "MHz",
          num_directors: numDirs,
          num_turns: numTurns,
          num_elements: numElem,
          spacing_lambda: spacingLam,
          steering_angle_deg: steerDeg,
          dish_diameter_m: dishDia,
        });
        setData(res);
      } catch (e: any) {
        setError(e.message || "Failed to compute radiation pattern.");
      }
    };
    void load();
  }, [ptype, freq, numDirs, numTurns, numElem, spacingLam, steerDeg, dishDia]);

  const exportCsv = () => {
    if (!data) return;
    const rows = ["angle_deg,e_plane_dbi,e_plane_norm_db,h_plane_dbi,h_plane_norm_db"];
    for (let i = 0; i < data.e_plane.angles_deg.length; i++) {
      rows.push([
        data.e_plane.angles_deg[i],
        data.e_plane.gain_dbi[i],
        data.e_plane.norm_db[i],
        data.h_plane.gain_dbi[i],
        data.h_plane.norm_db[i],
      ].join(","));
    }
    const blob = new Blob([rows.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `pattern_${ptype}_${freq}MHz.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-navy-800">Radiation Pattern Visualizer (2D Polar, Cartesian & 3D)</h2>
          <p className="text-sm text-slate-600">
            Interactive E-plane, H-plane, and 3D radiation patterns. Clearly labeled as <strong>ideal analytical far-field models</strong>.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
            Ideal Analytical Pattern
          </span>
          {data && (
            <button onClick={exportCsv} className="inline-flex items-center gap-1 rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-semibold text-navy-800 hover:border-teal-600">
              <Download className="h-3.5 w-3.5" /> CSV
            </button>
          )}
        </div>
      </div>

      {error && <div className="rounded-xl border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</div>}

      <div className="grid grid-cols-1 gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label className="text-xs font-bold uppercase text-slate-600">Antenna Type</label>
          <select value={ptype} onChange={(e) => setPtype(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            {PATTERN_TYPES.map((p) => (
              <option key={p.id} value={p.id}>{p.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs font-bold uppercase text-slate-600">Frequency (MHz)</label>
          <input type="number" min={1} value={freq} onChange={(e) => setFreq(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
        </div>
        {ptype === "yagi" && (
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Directors: {numDirs}</label>
            <input type="range" min={1} max={20} value={numDirs} onChange={(e) => setNumDirs(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
          </div>
        )}
        {ptype === "helical" && (
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Turns (N): {numTurns}</label>
            <input type="range" min={3} max={30} value={numTurns} onChange={(e) => setNumTurns(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
          </div>
        )}
        {ptype === "parabolic_dish" && (
          <div>
            <label className="text-xs font-bold uppercase text-slate-600">Dish Dia: {dishDia.toFixed(1)} m</label>
            <input type="range" step="0.1" min={0.2} max={3.0} value={dishDia} onChange={(e) => setDishDia(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
          </div>
        )}
        {ptype === "phased_array" && (
          <>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Elements N: {numElem}</label>
              <input type="range" min={2} max={32} value={numElem} onChange={(e) => setNumElem(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Spacing d/λ: {spacingLam.toFixed(2)}</label>
              <input type="range" min={0.25} max={1.5} step={0.05} value={spacingLam} onChange={(e) => setSpacingLam(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
            </div>
            <div>
              <label className="text-xs font-bold uppercase text-slate-600">Steering θ₀: {steerDeg}°</label>
              <input type="range" min={-65} max={65} value={steerDeg} onChange={(e) => setSteerDeg(Number(e.target.value))} className="mt-2 w-full accent-teal-600" />
            </div>
          </>
        )}
      </div>

      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-6">
            {[
              ["Peak Gain", `${data.metrics.peak_gain_dbi} dBi`],
              ["Main Lobe", `${data.metrics.main_lobe_deg}°`],
              ["HPBW (-3 dB)", `${data.metrics.hpbw_deg}°`],
              ["FNBW", `${data.metrics.fnbw_deg}°`],
              ["Front-to-Back", `${data.metrics.front_to_back_db} dB`],
              ["Side-Lobe Level", `${data.metrics.sidelobe_level_db} dB`],
            ].map(([k, v]) => (
              <div key={k} className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="text-[11px] uppercase text-slate-500">{k}</div>
                <div className="mt-1 text-base font-bold text-navy-800">{v}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <PlotlyChart
                data={[
                  {
                    type: "scatterpolar",
                    r: data.e_plane.norm_db,
                    theta: data.e_plane.angles_deg,
                    mode: "lines",
                    name: "E-Plane (dB)",
                    line: { color: "#0d9488", width: 2.5 },
                  },
                  {
                    type: "scatterpolar",
                    r: data.h_plane.norm_db,
                    theta: data.h_plane.angles_deg,
                    mode: "lines",
                    name: "H-Plane (dB)",
                    line: { color: "#6366f1", width: 2.2, dash: "dash" },
                  },
                ]}
                layout={{
                  title: "2D Polar E-Plane & H-Plane (Normalized dB)",
                  polar: { radialaxis: { range: [-40, 0] }, angularaxis: { direction: "clockwise" } },
                  legend: { orientation: "h", y: -0.15 },
                }}
              />
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <PlotlyChart
                data={[
                  {
                    type: "surface",
                    x: data.pattern_3d.x,
                    y: data.pattern_3d.y,
                    z: data.pattern_3d.z,
                    surfacecolor: data.pattern_3d.gain_dbi,
                    colorscale: "Viridis",
                    colorbar: { title: "dBi" },
                  },
                ]}
                layout={{
                  title: "3D Far-Field Radiation Lobe (Ideal Analytical)",
                  scene: {
                    xaxis: { title: "X" },
                    yaxis: { title: "Y" },
                    zaxis: { title: "Z" },
                  },
                }}
              />
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <PlotlyChart
              className="h-[300px] w-full"
              data={[
                {
                  type: "scatter",
                  mode: "lines",
                  x: data.e_plane.angles_deg,
                  y: data.e_plane.gain_dbi,
                  name: "E-Plane (dBi)",
                  line: { color: "#0d9488", width: 2.3 },
                },
                {
                  type: "scatter",
                  mode: "lines",
                  x: data.h_plane.angles_deg,
                  y: data.h_plane.gain_dbi,
                  name: "H-Plane (dBi)",
                  line: { color: "#6366f1", width: 2.0, dash: "dash" },
                },
                {
                  type: "scatter",
                  mode: "lines",
                  x: [0, 360],
                  y: [data.metrics.peak_gain_dbi - 3, data.metrics.peak_gain_dbi - 3],
                  name: "-3 dB (HPBW)",
                  line: { color: "#d97706", width: 1.4, dash: "dot" },
                },
              ]}
              layout={{
                title: "2D Cartesian E-Plane & H-Plane Cut (Absolute Gain, dBi)",
                xaxis: { title: "Angle (deg)", range: [0, 360] },
                yaxis: { title: "Gain (dBi)" },
                legend: { orientation: "h", y: -0.25 },
              }}
            />
          </div>
        </>
      )}
    </div>
  );
};
