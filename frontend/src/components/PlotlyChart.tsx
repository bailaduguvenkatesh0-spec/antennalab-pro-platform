import React, { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";

interface PlotlyChartProps {
  data: any[];
  layout: Record<string, unknown>;
  className?: string;
}

export const PlotlyChart: React.FC<PlotlyChartProps> = ({ data, layout, className = "w-full h-[380px]" }) => {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!ref.current) return;
    Plotly.newPlot(ref.current, data, { margin: { t: 40, r: 24, b: 32, l: 24 }, ...layout }, { responsive: true, displaylogo: false });
    return () => {
      if (ref.current) Plotly.purge(ref.current);
    };
  }, [data, layout]);

  return <div ref={ref} className={className} />;
};
