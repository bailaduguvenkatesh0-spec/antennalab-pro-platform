export type FreqUnit = "Hz" | "kHz" | "MHz" | "GHz";

export type NavSection =
  | "dashboard"
  | "library"
  | "omni"
  | "dir"
  | "formulas"
  | "calculator"
  | "patterns"
  | "link_budget"
  | "pcb_design"
  | "learning"
  | "reports"
  | "settings";

export interface AntennaDoc {
  id: string;
  name: string;
  category: "omnidirectional" | "directional";
  diagram_key: string;
  definition: string;
  working_principle: string;
  construction: string;
  radiation_pattern: string;
  formulas: string[];
  design_parameters: string[];
  advantages: string[];
  disadvantages: string[];
  applications: string[];
  design_procedure: string[];
  practical_example: string;
}

export interface FormulaItem {
  id: string;
  name: string;
  latex: string;
  variables: string;
  units: string;
}

export interface FormulaCategory {
  id: string;
  title: string;
  formulas: FormulaItem[];
}

export interface SubstrateMaterial {
  id: string;
  name: string;
  er_nominal: number;
  er_range: string;
  loss_tangent: number;
  thickness_options_mm: number[];
  default_thickness_mm: number;
  copper_thickness_um: number;
  copper_oz: string;
  freq_limit_ghz: number;
  characteristics: string;
  recommended_use: string;
}

export interface LengthConv {
  m: number;
  cm: number;
  mm: number;
}
