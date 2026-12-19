import React from "react";

interface SmithChartSvgProps {
  gammaRe: number;
  gammaIm: number;
  zNormRe: number;
  zNormIm: number;
  vswr: number;
}

/**
 * Interactive-precision SVG Smith Chart showing constant R/X circles,
 * VSWR = 2.0 target ring, load |Gamma| circle, and normalized Z_L/Z0 marker.
 */
export const SmithChartSvg: React.FC<SmithChartSvgProps> = ({ gammaRe, gammaIm, zNormRe, zNormIm, vswr }) => {
  const size = 240;
  const cx = size / 2;
  const cy = size / 2;
  const R = 98;
  const sx = (re: number) => cx + re * R;
  const sy = (im: number) => cy - im * R;
  const mag = Math.min(1, Math.hypot(gammaRe, gammaIm));
  const clipId = "smith-unit-clip";

  return (
    <div className="flex flex-col items-center">
      <svg viewBox={`0 0 ${size} ${size}`} className="h-[230px] w-[230px]" aria-label="Smith Chart">
        <defs>
          <clipPath id={clipId}>
            <circle cx={cx} cy={cy} r={R} />
          </clipPath>
        </defs>
        <circle cx={cx} cy={cy} r={R} className="fill-slate-50 stroke-slate-400" strokeWidth={1.5} />
        <g clipPath={`url(#${clipId})`}>
          {/* Constant resistance circles: center (r/(r+1), 0), radius 1/(r+1) */}
          {[0.2, 0.5, 1, 2, 5].map((r) => (
            <circle
              key={`r-${r}`}
              cx={sx(r / (r + 1))}
              cy={sy(0)}
              r={R / (r + 1)}
              fill="none"
              stroke="rgba(100,116,139,0.32)"
              strokeWidth={r === 1 ? 1.2 : 0.8}
            />
          ))}
          {/* Constant reactance circles: center (1, 1/x), radius 1/|x| */}
          {[0.5, 1, 2, 5, -0.5, -1, -2, -5].map((x) => (
            <circle
              key={`x-${x}`}
              cx={sx(1)}
              cy={sy(1 / x)}
              r={R / Math.abs(x)}
              fill="none"
              stroke="rgba(100,116,139,0.28)"
              strokeWidth={0.8}
            />
          ))}
          {/* Real axis */}
          <line x1={cx - R} y1={cy} x2={cx + R} y2={cy} stroke="rgba(100,116,139,0.5)" strokeWidth={1} />
          {/* VSWR = 2.0 dashed ring (|Gamma| = 1/3) */}
          <circle cx={cx} cy={cy} r={R / 3} fill="none" stroke="#d97706" strokeWidth={1.2} strokeDasharray="4 3" />
          {/* Current |Gamma| circle */}
          <circle cx={cx} cy={cy} r={mag * R} fill="none" stroke="#0d9488" strokeWidth={1.3} strokeDasharray="3 3" />
          {/* Load point */}
          <circle cx={sx(gammaRe)} cy={sy(gammaIm)} r={5.2} fill="#dc2626" stroke="#ffffff" strokeWidth={1.5} />
        </g>
        <text x={cx} y={cy - R - 6} textAnchor="middle" fontSize="9.5" fill="#64748b">+j1</text>
        <text x={cx} y={cy + R + 12} textAnchor="middle" fontSize="9.5" fill="#64748b">-j1</text>
        <text x={cx - R - 6} y={cy + 3} textAnchor="end" fontSize="9.5" fill="#64748b">0</text>
        <text x={cx + R + 6} y={cy + 3} textAnchor="start" fontSize="9.5" fill="#64748b">∞</text>
      </svg>
      <div className="mt-1 font-mono text-[11px] text-slate-600">
        z = {zNormRe.toFixed(2)} {zNormIm >= 0 ? "+" : "−"} j{Math.abs(zNormIm).toFixed(2)} | VSWR {Number.isFinite(vswr) ? vswr.toFixed(2) : "∞"}:1{" "}
        <span className="text-amber-600">(amber ring = VSWR 2:1)</span>
      </div>
    </div>
  );
};
