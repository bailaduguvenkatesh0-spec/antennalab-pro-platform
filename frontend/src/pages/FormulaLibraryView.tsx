import React, { useMemo, useState } from "react";
import { Download, Search } from "lucide-react";
import { api } from "../api/client";
import { MathBlock } from "../components/MathBlock";
import type { FormulaCategory } from "../types/antenna";

interface FormulaLibraryViewProps {
  categories: FormulaCategory[];
}

export const FormulaLibraryView: React.FC<FormulaLibraryViewProps> = ({ categories }) => {
  const [query, setQuery] = useState("");
  const [busy, setBusy] = useState(false);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return categories;
    return categories
      .map((cat) => {
        if (cat.title.toLowerCase().includes(q)) return cat;
        const matches = cat.formulas.filter(
          (f) =>
            f.name.toLowerCase().includes(q) ||
            f.latex.toLowerCase().includes(q) ||
            f.variables.toLowerCase().includes(q)
        );
        return { ...cat, formulas: matches };
      })
      .filter((c) => c.formulas.length > 0);
  }, [categories, query]);

  const handleDownloadFormulaBook = async () => {
    setBusy(true);
    try {
      await api.exportDocx({
        title: "Complete Antenna Engineering Formula Book & Design Reference",
        author: "AntennaLab Pro",
        antenna_type: "half_wave_dipole",
        frequency: 2450,
        frequency_unit: "MHz",
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-navy-800">Complete Antenna Formula Library (14 Categories)</h2>
          <p className="text-sm text-slate-600">
            KaTeX-rendered mathematical equations with physical variables, units, and exportable Word formula book.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search formulas (e.g. Friis, VSWR, patch)..."
              className="w-64 rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
            />
          </div>
          <button
            onClick={handleDownloadFormulaBook}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-700 disabled:opacity-50"
          >
            <Download className="h-4 w-4" />
            {busy ? "Generating..." : "DOCX Formula Book"}
          </button>
        </div>
      </div>

      <div className="space-y-5">
        {filtered.map((cat) => (
          <div key={cat.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="border-b border-slate-100 pb-2 text-base font-bold text-navy-800">{cat.title}</h3>
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
              {cat.formulas.map((f) => (
                <div key={f.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-navy-800">{f.name}</span>
                    <span className="rounded bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-700">
                      {f.units}
                    </span>
                  </div>
                  <MathBlock latex={f.latex} className="my-2 text-slate-900" />
                  <p className="text-xs text-slate-600">{f.variables}</p>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
