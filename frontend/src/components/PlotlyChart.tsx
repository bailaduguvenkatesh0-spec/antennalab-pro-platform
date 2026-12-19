import React, { useEffect, useRef, useState } from "react";
import Plotly from "plotly.js-dist-min";

interface PlotlyChartProps {
  data: any[];
  layout: Record<string, unknown>;
  className?: string;
}

export const PlotlyChart: React.FC<PlotlyChartProps> = ({ data, layout, className = "w-full h-[380px]" }) => {
  const ref = useRef<HTMLDivElement | null>(null);
  const [isDark, setIsDark] = useState<boolean>(() =>
    typeof document !== "undefined" ? document.documentElement.classList.contains("dark") : false
  );

  useEffect(() => {
    const obs = new MutationObserver(() => {
      setIsDark(document.documentElement.classList.contains("dark"));
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  useEffect(() => {
    if (!ref.current) return;
    const fg = isDark ? "#e2e8f0" : "#0f172a";
    const grid = isDark ? "rgba(148,163,184,0.22)" : "rgba(15,23,42,0.12)";
    const themedLayout: Record<string, any> = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { color: fg, size: 11 },
      margin: { t: 40, r: 24, b: 36, l: 42 },
      ...layout,
    };
    if (themedLayout.xaxis) themedLayout.xaxis = { gridcolor: grid, zerolinecolor: grid, ...themedLayout.xaxis };
    if (themedLayout.yaxis) themedLayout.yaxis = { gridcolor: grid, zerolinecolor: grid, ...themedLayout.yaxis };
    if (themedLayout.polar) {
      themedLayout.polar = {
        bgcolor: "rgba(0,0,0,0)",
        ...themedLayout.polar,
        radialaxis: { gridcolor: grid, linecolor: grid, ...(themedLayout.polar.radialaxis || {}) },
        angularaxis: { gridcolor: grid, linecolor: grid, ...(themedLayout.polar.angularaxis || {}) },
      };
    }
    if (themedLayout.scene) {
      themedLayout.scene = {
        ...themedLayout.scene,
        xaxis: { gridcolor: grid, color: fg, ...(themedLayout.scene.xaxis || {}) },
        yaxis: { gridcolor: grid, color: fg, ...(themedLayout.scene.yaxis || {}) },
        zaxis: { gridcolor: grid, color: fg, ...(themedLayout.scene.zaxis || {}) },
      };
    }
    Plotly.newPlot(ref.current, data, themedLayout, { responsive: true, displaylogo: false });
    return () => {
      if (ref.current) Plotly.purge(ref.current);
    };
  }, [data, layout, isDark]);

  return <div ref={ref} className={className} />;
};
