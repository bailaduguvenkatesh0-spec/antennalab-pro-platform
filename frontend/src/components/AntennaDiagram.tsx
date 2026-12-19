import React from "react";

interface AntennaDiagramProps {
  typeId: string;
}

export const AntennaDiagram: React.FC<AntennaDiagramProps> = ({ typeId }) => {
  const navy = "#0d1b38";
  const teal = "#0d9488";
  const slate = "#64748b";

  const renderShape = () => {
    switch (typeId) {
      case "dipole":
      case "half_wave_dipole":
      case "sleeve_dipole":
        return (
          <>
            <line x1="140" y1="25" x2="140" y2="85" stroke={navy} strokeWidth="4" />
            <line x1="140" y1="95" x2="140" y2="155" stroke={navy} strokeWidth="4" />
            {typeId === "sleeve_dipole" && (
              <rect x="132" y="95" width="16" height="50" fill="none" stroke={teal} strokeWidth="2.5" />
            )}
            <circle cx="140" cy="90" r="5" fill={teal} />
            <line x1="140" y1="90" x2="80" y2="90" stroke={slate} strokeWidth="2" strokeDasharray="4 2" />
            <text x="150" y="55" fontSize="11" fill={navy}>Arm (L/2)</text>
            <text x="150" y="130" fontSize="11" fill={navy}>{typeId === "sleeve_dipole" ? "Sleeve (λ/4)" : "Arm (L/2)"}</text>
            <text x="52" y="84" fontSize="10" fill={teal}>Feed</text>
          </>
        );
      case "quarter_wave_monopole":
      case "whip":
      case "vertical":
      case "ground_plane":
      case "collinear":
      case "rubber_duck":
        return (
          <>
            <line x1="60" y1="135" x2="220" y2="135" stroke={navy} strokeWidth="4" />
            {typeId === "ground_plane" && (
              <>
                <line x1="140" y1="135" x2="85" y2="168" stroke={teal} strokeWidth="2.5" />
                <line x1="140" y1="135" x2="195" y2="168" stroke={teal} strokeWidth="2.5" />
              </>
            )}
            {typeId === "rubber_duck" ? (
              <path
                d="M140,130 C152,124 128,116 140,110 C152,104 128,96 140,90 C152,84 128,76 140,70 C152,64 128,56 140,50"
                fill="none"
                stroke={teal}
                strokeWidth="3"
              />
            ) : typeId === "collinear" ? (
              <>
                <line x1="140" y1="132" x2="140" y2="95" stroke={navy} strokeWidth="4" />
                <circle cx="140" cy="88" r="5" fill="none" stroke={teal} strokeWidth="2.5" />
                <line x1="140" y1="81" x2="140" y2="45" stroke={navy} strokeWidth="4" />
                <circle cx="140" cy="38" r="5" fill="none" stroke={teal} strokeWidth="2.5" />
                <line x1="140" y1="31" x2="140" y2="14" stroke={navy} strokeWidth="4" />
              </>
            ) : (
              <line x1="140" y1="132" x2="140" y2="30" stroke={navy} strokeWidth="4" />
            )}
            <circle cx="140" cy="135" r="5" fill={teal} />
            <text x="150" y="75" fontSize="11" fill={navy}>Radiator</text>
            <text x="72" y="152" fontSize="10" fill={slate}>{typeId === "ground_plane" ? "45° Radials" : "Ground Plane"}</text>
          </>
        );
      case "discone":
        return (
          <>
            <line x1="100" y1="45" x2="180" y2="45" stroke={navy} strokeWidth="4" />
            <polygon points="140,55 85,145 195,145" fill="rgba(13,148,136,0.12)" stroke={teal} strokeWidth="2.5" />
            <circle cx="140" cy="50" r="4" fill={teal} />
            <text x="186" y="49" fontSize="10" fill={navy}>Top Disc</text>
            <text x="152" y="110" fontSize="10" fill={teal}>60° Cone</text>
          </>
        );
      case "yagi_uda":
        return (
          <>
            <line x1="45" y1="90" x2="245" y2="90" stroke={slate} strokeWidth="3.5" />
            <line x1="65" y1="30" x2="65" y2="150" stroke={navy} strokeWidth="4" />
            <line x1="110" y1="38" x2="110" y2="142" stroke={teal} strokeWidth="4.5" />
            <line x1="155" y1="44" x2="155" y2="136" stroke={navy} strokeWidth="3.5" />
            <line x1="195" y1="47" x2="195" y2="133" stroke={navy} strokeWidth="3.5" />
            <line x1="232" y1="50" x2="232" y2="130" stroke={navy} strokeWidth="3.5" />
            <text x="48" y="22" fontSize="10" fill={navy}>Refl</text>
            <text x="95" y="22" fontSize="10" fill={teal}>Driven</text>
            <text x="170" y="22" fontSize="10" fill={navy}>Directors →</text>
          </>
        );
      case "parabolic_dish":
        return (
          <>
            <path d="M90,30 Q180,90 90,150" fill="none" stroke={navy} strokeWidth="4.5" />
            <line x1="135" y1="90" x2="175" y2="90" stroke={teal} strokeWidth="2.5" />
            <polygon points="175,82 190,90 175,98" fill={teal} />
            <line x1="90" y1="30" x2="175" y2="90" stroke={slate} strokeDasharray="3 3" />
            <line x1="90" y1="150" x2="175" y2="90" stroke={slate} strokeDasharray="3 3" />
            <text x="165" y="75" fontSize="10" fill={teal}>Feed (F)</text>
            <text x="52" y="94" fontSize="10" fill={navy}>Dish (D)</text>
          </>
        );
      case "horn":
        return (
          <>
            <rect x="40" y="74" width="55" height="32" fill="rgba(13,27,56,0.1)" stroke={navy} strokeWidth="3" />
            <polygon points="95,74 220,35 220,145 95,106" fill="rgba(13,148,136,0.14)" stroke={teal} strokeWidth="3" />
            <text x="44" y="66" fontSize="10" fill={navy}>TE10 WG</text>
            <text x="148" y="28" fontSize="10" fill={teal}>Flared Aperture (aH × bE)</text>
          </>
        );
      case "microstrip_patch":
      case "microstrip_array":
        return (
          <>
            <rect x="55" y="30" width="170" height="120" rx="4" fill="#f1f5f9" stroke={slate} strokeWidth="2" />
            {typeId === "microstrip_array" ? (
              <>
                <rect x="75" y="45" width="48" height="38" fill={teal} opacity="0.85" />
                <rect x="157" y="45" width="48" height="38" fill={teal} opacity="0.85" />
                <rect x="75" y="100" width="48" height="38" fill={teal} opacity="0.85" />
                <rect x="157" y="100" width="48" height="38" fill={teal} opacity="0.85" />
                <line x1="99" y1="83" x2="99" y2="100" stroke={navy} strokeWidth="2.5" />
                <line x1="181" y1="83" x2="181" y2="100" stroke={navy} strokeWidth="2.5" />
                <line x1="99" y1="92" x2="181" y2="92" stroke={navy} strokeWidth="2.5" />
                <line x1="140" y1="92" x2="140" y2="155" stroke={navy} strokeWidth="3" />
              </>
            ) : (
              <>
                <rect x="90" y="50" width="100" height="75" fill={teal} opacity="0.88" stroke={navy} strokeWidth="2" />
                <rect x="134" y="105" width="12" height="22" fill="#f1f5f9" />
                <line x1="140" y1="108" x2="140" y2="155" stroke={navy} strokeWidth="4" />
                <text x="196" y="92" fontSize="10" fill={navy}>L</text>
                <text x="135" y="44" fontSize="10" fill={navy}>W</text>
                <text x="150" y="143" fontSize="10" fill={teal}>Inset y0</text>
              </>
            )}
          </>
        );
      case "helical":
        return (
          <>
            <line x1="60" y1="40" x2="60" y2="140" stroke={navy} strokeWidth="5" />
            <path
              d="M62,90 C80,45 95,45 110,90 C125,135 140,135 155,90 C170,45 185,45 200,90 C215,135 230,135 245,90"
              fill="none"
              stroke={teal}
              strokeWidth="3.5"
            />
            <text x="45" y="30" fontSize="10" fill={navy}>GND Cup</text>
            <text x="120" y="35" fontSize="10" fill={teal}>C ≈ λ, α ≈ 12.5°</text>
          </>
        );
      case "log_periodic":
        return (
          <>
            <line x1="55" y1="90" x2="235" y2="90" stroke={slate} strokeWidth="3" />
            <line x1="70" y1="25" x2="70" y2="155" stroke={navy} strokeWidth="3.5" />
            <line x1="105" y1="38" x2="105" y2="142" stroke={navy} strokeWidth="3.5" />
            <line x1="138" y1="48" x2="138" y2="132" stroke={navy} strokeWidth="3.5" />
            <line x1="168" y1="58" x2="168" y2="122" stroke={navy} strokeWidth="3.5" />
            <line x1="195" y1="67" x2="195" y2="113" stroke={navy} strokeWidth="3.5" />
            <line x1="220" y1="74" x2="220" y2="106" stroke={teal} strokeWidth="3.5" />
            <text x="180" y="32" fontSize="10" fill={teal}>Beam → (Apex)</text>
          </>
        );
      case "phased_array":
        return (
          <>
            <line x1="40" y1="130" x2="240" y2="130" stroke={navy} strokeWidth="3" />
            {[60, 92, 124, 156, 188, 220].map((x, i) => (
              <g key={x}>
                <rect x={x - 7} y="102" width="14" height="24" fill={teal} rx="2" />
                <text x={x - 10} y="148" fontSize="9" fill={slate}>φ{i}</text>
              </g>
            ))}
            <line x1="140" y1="100" x2="185" y2="30" stroke={teal} strokeWidth="2.5" strokeDasharray="5 3" />
            <text x="172" y="45" fontSize="10" fill={teal}>Steered θ₀</text>
          </>
        );
      case "slot":
        return (
          <>
            <rect x="55" y="35" width="170" height="110" fill="rgba(13,27,56,0.12)" stroke={navy} strokeWidth="2.5" />
            <rect x="85" y="83" width="110" height="14" fill="#ffffff" stroke={teal} strokeWidth="2.5" />
            <circle cx="115" cy="90" r="4" fill={teal} />
            <text x="108" y="72" fontSize="10" fill={navy}>Slot L ≈ 0.48λ</text>
          </>
        );
      case "panel":
      default:
        return (
          <>
            <rect x="85" y="25" width="16" height="130" fill={navy} rx="2" />
            <rect x="115" y="38" width="14" height="22" fill={teal} />
            <rect x="115" y="78" width="14" height="22" fill={teal} />
            <rect x="115" y="118" width="14" height="22" fill={teal} />
            <path d="M145,45 Q210,90 145,135" fill="none" stroke={teal} strokeWidth="2.5" strokeDasharray="4 3" />
            <text x="155" y="35" fontSize="10" fill={teal}>Sector Beam</text>
            <text x="40" y="92" fontSize="10" fill={navy}>Backplane</text>
          </>
        );
    }
  };

  return (
    <svg viewBox="0 0 280 180" className="w-full max-w-[280px] rounded-lg border border-slate-200 bg-white p-2">
      {renderShape()}
    </svg>
  );
};
