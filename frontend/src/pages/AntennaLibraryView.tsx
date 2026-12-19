import React, { useMemo, useState } from "react";
import { Calculator, Radio, Search } from "lucide-react";
import { AntennaDiagram } from "../components/AntennaDiagram";
import { MathBlock } from "../components/MathBlock";
import type { AntennaDoc } from "../types/antenna";

interface AntennaLibraryViewProps {
  antennas: AntennaDoc[];
  filterCategory?: "omnidirectional" | "directional" | "all";
  onOpenCalculator: (antennaId: string) => void;
  onOpenPattern: (antennaId: string) => void;
}

export const AntennaLibraryView: React.FC<AntennaLibraryViewProps> = ({
  antennas,
  filterCategory = "all",
  onOpenCalculator,
  onOpenPattern,
}) => {
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string>(antennas[0]?.id ?? "half_wave_dipole");

  const filtered = useMemo(() => {
    return antennas.filter((a) => {
      if (filterCategory !== "all" && a.category !== filterCategory) return false;
      const q = search.trim().toLowerCase();
      if (!q) return true;
      return (
        a.name.toLowerCase().includes(q) ||
        a.definition.toLowerCase().includes(q) ||
        a.applications.some((app) => app.toLowerCase().includes(q))
      );
    });
  }, [antennas, filterCategory, search]);

  const active = filtered.find((a) => a.id === selectedId) ?? filtered[0] ?? null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-navy-800">
            {filterCategory === "omnidirectional"
              ? "Omnidirectional Antennas (10 Reference Designs)"
              : filterCategory === "directional"
                ? "Directional Antennas (10 Reference Designs)"
                : "Complete Antenna Engineering Library (20 Topologies)"}
          </h2>
          <p className="text-sm text-slate-600">
            Select any topology for definitions, working principles, construction, diagrams, formulas, design procedures, and solved examples.
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search antenna or application..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-4">
          {filtered.map((a) => {
            const isSel = active?.id === a.id;
            return (
              <button
                key={a.id}
                onClick={() => setSelectedId(a.id)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  isSel
                    ? "border-teal-600 bg-navy-800 text-white shadow-sm"
                    : "border-slate-200 bg-white text-slate-800 hover:border-teal-500"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-sm">{a.name}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      isSel ? "bg-teal-500 text-navy-900" : "bg-navy-50 text-navy-700"
                    }`}
                  >
                    {a.category === "omnidirectional" ? "Omni" : "Dir"}
                  </span>
                </div>
                <p className={`mt-1 line-clamp-2 text-xs ${isSel ? "text-slate-200" : "text-slate-500"}`}>
                  {a.definition}
                </p>
              </button>
            );
          })}
        </div>

        <div className="lg:col-span-8">
          {active ? (
            <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <span className="rounded bg-teal-50 px-2 py-0.5 text-xs font-semibold uppercase text-teal-700">
                    {active.category}
                  </span>
                  <h3 className="mt-1 text-xl font-bold text-navy-800">{active.name}</h3>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => onOpenCalculator(active.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3 py-2 text-xs font-semibold text-white hover:bg-navy-700"
                  >
                    <Calculator className="h-3.5 w-3.5" /> Open Calculator
                  </button>
                  <button
                    onClick={() => onOpenPattern(active.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
                  >
                    <Radio className="h-3.5 w-3.5" /> View Pattern
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
                <div className="space-y-3 md:col-span-2">
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-teal-700">Definition</h4>
                    <p className="mt-1 text-sm text-slate-700">{active.definition}</p>
                  </div>
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-teal-700">Working Principle</h4>
                    <p className="mt-1 text-sm text-slate-700">{active.working_principle}</p>
                  </div>
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-teal-700">Construction</h4>
                    <p className="mt-1 text-sm text-slate-700">{active.construction}</p>
                  </div>
                </div>
                <div className="flex flex-col items-center justify-center rounded-xl bg-slate-50 p-3">
                  <AntennaDiagram typeId={active.diagram_key} />
                  <span className="mt-2 text-[11px] font-medium text-slate-500">Schematic Topology</span>
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-teal-700">Radiation Pattern Characteristics</h4>
                <p className="mt-1 text-sm text-slate-700">{active.radiation_pattern}</p>
              </div>

              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-teal-700">Mathematical Formulas</h4>
                <div className="mt-2 space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
                  {active.formulas.map((f, idx) => (
                    <MathBlock key={idx} latex={f} />
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-slate-200 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-navy-700">Design Parameters</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-sm text-slate-700">
                    {active.design_parameters.map((p) => <li key={p}>{p}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl border border-slate-200 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-navy-700">Applications</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-sm text-slate-700">
                    {active.applications.map((p) => <li key={p}>{p}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-800">Advantages</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-sm text-slate-700">
                    {active.advantages.map((p) => <li key={p}>{p}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-amber-800">Disadvantages</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-sm text-slate-700">
                    {active.disadvantages.map((p) => <li key={p}>{p}</li>)}
                  </ul>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-xl bg-navy-50 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-navy-800">Design Procedure</h4>
                  <ul className="mt-2 space-y-1 text-sm text-navy-900">
                    {active.design_procedure.map((s) => <li key={s}>{s}</li>)}
                  </ul>
                </div>
                <div className="rounded-xl bg-teal-50 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-teal-800">Practical Solved Example</h4>
                  <p className="mt-2 text-sm text-slate-800">{active.practical_example}</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              No antennas match your search filter.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
