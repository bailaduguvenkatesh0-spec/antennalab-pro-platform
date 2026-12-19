import type { AntennaDoc, FormulaCategory, SubstrateMaterial } from "../types/antenna";

async function requestJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

async function downloadBlob(url: string, body: unknown, filename: string): Promise<void> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const objUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = objUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(objUrl);
}

export const api = {
  health: () => requestJson<{ status: string; service: string }>("/api/health"),
  wave: (frequency: number, unit: string) =>
    requestJson<Record<string, number>>(`/api/wave?frequency=${frequency}&unit=${unit}`),
  antennas: async (category?: string) => {
    const q = category ? `?category=${encodeURIComponent(category)}` : "";
    const data = await requestJson<{ items: AntennaDoc[] }>(`/api/antennas${q}`);
    return data.items;
  },
  formulas: async (q?: string) => {
    const qs = q ? `?q=${encodeURIComponent(q)}` : "";
    const data = await requestJson<{ categories: FormulaCategory[] }>(`/api/formulas${qs}`);
    return data.categories;
  },
  substrates: async () => {
    const data = await requestJson<{ items: SubstrateMaterial[] }>("/api/substrates");
    return data.items;
  },
  learning: () => requestJson<any>("/api/learning"),
  designs: async () => {
    const data = await requestJson<{ items: any[] }>("/api/designs");
    return data.items;
  },
  calcAntenna: (antenna_type: string, params: Record<string, unknown>, save_title?: string) =>
    requestJson<any>("/api/calculate/antenna", {
      method: "POST",
      body: JSON.stringify({ antenna_type, params, save_title }),
    }),
  calcPattern: (antenna_type: string, params: Record<string, unknown>) =>
    requestJson<any>("/api/calculate/pattern", {
      method: "POST",
      body: JSON.stringify({ antenna_type, params }),
    }),
  calcMatching: (payload: Record<string, unknown>) =>
    requestJson<any>("/api/calculate/matching", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  calcBwPol: (payload: Record<string, unknown>) =>
    requestJson<any>("/api/calculate/bandwidth-polarization", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  calcLinkBudget: (payload: Record<string, unknown>) =>
    requestJson<any>("/api/calculate/link-budget", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  exportKicad: (antenna_type: string, params: Record<string, unknown>) =>
    downloadBlob("/api/export/kicad", { antenna_type, params }, `${antenna_type}.kicad_mod`),
  exportNec2: (antenna_type: string, params: Record<string, unknown>) =>
    downloadBlob("/api/export/nec2", { antenna_type, params }, `${antenna_type}.nec`),
  exportOpenEms: (antenna_type: string, params: Record<string, unknown>) =>
    downloadBlob("/api/export/openems", { antenna_type, params }, `${antenna_type}_openems.m`),
  exportDocx: (payload: Record<string, unknown>) =>
    downloadBlob("/api/export/docx", payload, "AntennaLab_Pro_Report.docx"),
  exportPdf: (payload: Record<string, unknown>) =>
    downloadBlob("/api/export/pdf", payload, "AntennaLab_Pro_Report.pdf"),
};
