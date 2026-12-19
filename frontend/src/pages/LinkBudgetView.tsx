import React, { useEffect, useState } from "react";
import { api } from "../api/client";
import { PlotlyChart } from "../components/PlotlyChart";
import type { FreqUnit } from "../types/antenna";

export const LinkBudgetView: React.FC = () => {
  const [freq, setFreq] = useState(2450);
  const [unit, setUnit] = useState<FreqUnit>("MHz");
  const [distanceKm, setDistanceKm] = useState(1.5);
  const [txPowerDbm, setTxPowerDbm] = useState(19);
  const [txGain, setTxGain] = useState(3.2);
  const [rxGain, setRxGain] = useState(3.2);
  const [txCable, setTxCable] = useState(0.5);
  const [txConn, setTxConn] = useState(0.2);
  const [rxCable, setRxCable] = useState(0.5);
  const [rxConn, setRxConn] = useState(0.2);
  const [polLoss, setPolLoss] = useState(0.3);
  const [pointLoss, setPointLoss] = useState(0.2);
  const [fadeMargin, setFadeMargin] = useState(12.0);
  const [rxSens, setRxSens] = useState(-103.0);
  const [res, setRes] = useState<any>(null);

  useEffect(() => {
    const run = async () => {
      const r = await api.calcLinkBudget({
        frequency: freq,
        frequency_unit: unit,
        distance_km: Math.max(0.01, distanceKm),
        tx_power_dbm: txPowerDbm,
        tx_gain_dbi: txGain,
        rx_gain_dbi: rxGain,
        tx_cable_loss_db: txCable,
        tx_connector_loss_db: txConn,
        rx_cable_loss_db: rxCable,
        rx_connector_loss_db: rxConn,
        polarization_loss_db: polLoss,
        pointing_loss_db: pointLoss,
        misc_fade_margin_db: fadeMargin,
        rx_sensitivity_dbm: rxSens,
      });
      setRes(r);
    };
    void run();
  }, [freq, unit, distanceKm, txPowerDbm, txGain, rxGain, txCable, txConn, rxCable, rxConn, polLoss, pointLoss, fadeMargin, rxSens]);

  const sweepDistances = Array.from({ length: 25 }, (_, i) => Number(((i + 1) * Math.max(0.2, distanceKm / 10)).toFixed(2)));
  const sweepPrx = res
    ? sweepDistances.map((d) => {
        const deltaFspl = 20 * Math.log10(d / Math.max(0.01, distanceKm));
        return Number((res.received_power_dbm - deltaFspl).toFixed(2));
      })
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-navy-800">RF Communication & Friis Link-Budget Calculator</h2>
        <p className="text-sm text-slate-600">
          Computes FSPL, EIRP, received power, cable/connector/polarization/pointing losses, fade margin, and maximum LOS range.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="grid grid-cols-2 gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5">
          <div>
            <label className="text-[11px] font-bold uppercase text-slate-500">Frequency</label>
            <input type="number" value={freq} onChange={(e) => setFreq(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm" />
          </div>
          <div>
            <label className="text-[11px] font-bold uppercase text-slate-500">Unit</label>
            <select value={unit} onChange={(e) => setUnit(e.target.value as FreqUnit)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm">
              <option value="MHz">MHz</option>
              <option value="GHz">GHz</option>
            </select>
          </div>
          {[
            ["Range (km)", distanceKm, setDistanceKm, 0.1],
            ["TX Power (dBm)", txPowerDbm, setTxPowerDbm, 0.5],
            ["TX Gain (dBi)", txGain, setTxGain, 0.1],
            ["RX Gain (dBi)", rxGain, setRxGain, 0.1],
            ["TX Cable Loss (dB)", txCable, setTxCable, 0.1],
            ["TX Conn Loss (dB)", txConn, setTxConn, 0.1],
            ["RX Cable Loss (dB)", rxCable, setRxCable, 0.1],
            ["RX Conn Loss (dB)", rxConn, setRxConn, 0.1],
            ["Polarization Loss (dB)", polLoss, setPolLoss, 0.1],
            ["Pointing Loss (dB)", pointLoss, setPointLoss, 0.1],
            ["Fade Margin (dB)", fadeMargin, setFadeMargin, 0.5],
            ["RX Sensitivity (dBm)", rxSens, setRxSens, 1],
          ].map(([label, val, setter, step]: any) => (
            <div key={label}>
              <label className="text-[11px] font-bold uppercase text-slate-500">{label}</label>
              <input
                type="number"
                step={step}
                value={val}
                onChange={(e) => setter(Number(e.target.value))}
                className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
          ))}
        </div>

        <div className="space-y-5 lg:col-span-7">
          {res && (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">FSPL</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{res.fspl_db} dB</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">EIRP</div>
                  <div className="mt-1 text-lg font-bold text-navy-800">{res.eirp_dbm} dBm</div>
                  <div className="text-[11px] text-slate-500">{res.eirp_watts} W</div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <div className="text-xs text-slate-500">Received Power</div>
                  <div className="mt-1 text-lg font-bold text-teal-700">{res.received_power_dbm} dBm</div>
                </div>
                <div className={`rounded-xl border p-4 ${res.link_viable ? "border-emerald-300 bg-emerald-50" : "border-red-300 bg-red-50"}`}>
                  <div className="text-xs text-slate-600">Link Margin</div>
                  <div className="mt-1 text-lg font-bold text-navy-900">{res.link_margin_db} dB</div>
                  <div className="text-[11px] font-semibold">{res.link_viable ? `VIABLE (Max ${res.max_los_range_km} km)` : "LINK FAILS"}</div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <PlotlyChart
                  className="h-[300px] w-full"
                  data={[
                    { x: sweepDistances, y: sweepPrx, type: "scatter", mode: "lines+markers", name: "Received Power (dBm)", line: { color: "#0d1b38", width: 2.5 } },
                    { x: [sweepDistances[0], sweepDistances[sweepDistances.length - 1]], y: [rxSens, rxSens], type: "scatter", mode: "lines", name: "RX Sensitivity", line: { color: "#dc2626", dash: "dash" } },
                  ]}
                  layout={{
                    title: "Received Power vs. Slant Range",
                    xaxis: { title: "Distance (km)" },
                    yaxis: { title: "Power (dBm)" },
                  }}
                />
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="text-xs font-bold uppercase tracking-wider text-navy-800">Equation Breakdown</h3>
                <ul className="mt-2 space-y-1 text-xs font-mono text-slate-700">
                  {res.breakdown_steps.map((s: string, i: number) => <li key={i}>{s}</li>)}
                </ul>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
