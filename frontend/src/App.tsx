import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  BookOpen,
  Calculator,
  Compass,
  Cpu,
  FileText,
  GraduationCap,
  Home,
  Layers,
  Menu,
  Moon,
  Radio,
  Settings,
  Signal,
  Sun,
  X,
} from "lucide-react";
import { api } from "./api/client";
import { AntennaLibraryView } from "./pages/AntennaLibraryView";
import { CalculatorView } from "./pages/CalculatorView";
import { DashboardView, SettingsView } from "./pages/DashboardAndSettings";
import { FormulaLibraryView } from "./pages/FormulaLibraryView";
import { LearningView } from "./pages/LearningView";
import { LinkBudgetView } from "./pages/LinkBudgetView";
import { PatternView } from "./pages/PatternView";
import { PcbDesignView } from "./pages/PcbDesignView";
import { ReportsView } from "./pages/ReportsView";
import type { AntennaDoc, FormulaCategory, NavSection, SubstrateMaterial } from "./types/antenna";

const NAV_ITEMS: { id: NavSection; label: string; icon: React.ComponentType<any> }[] = [
  { id: "dashboard", label: "Dashboard", icon: Home },
  { id: "library", label: "Antenna Library", icon: BookOpen },
  { id: "omni", label: "Omnidirectional Antennas", icon: Radio },
  { id: "dir", label: "Directional Antennas", icon: Compass },
  { id: "formulas", label: "Formula Library", icon: Layers },
  { id: "calculator", label: "Antenna Calculator", icon: Calculator },
  { id: "patterns", label: "Radiation Pattern", icon: Activity },
  { id: "link_budget", label: "RF Link Budget", icon: Signal },
  { id: "pcb_design", label: "PCB Antenna Design", icon: Cpu },
  { id: "learning", label: "Learning Centre", icon: GraduationCap },
  { id: "reports", label: "Reports", icon: FileText },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function App() {
  const [section, setSection] = useState<NavSection>("dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [antennas, setAntennas] = useState<AntennaDoc[]>([]);
  const [categories, setCategories] = useState<FormulaCategory[]>([]);
  const [substrates, setSubstrates] = useState<SubstrateMaterial[]>([]);
  const [learning, setLearning] = useState<any>(null);
  const [savedDesigns, setSavedDesigns] = useState<any[]>([]);
  const [selectedAntenna, setSelectedAntenna] = useState("half_wave_dipole");
  const [defaultZ0, setDefaultZ0] = useState(50);
  const [apiStatus, setApiStatus] = useState("Connecting...");
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem("antennalab-theme") === "dark";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    try {
      localStorage.setItem("antennalab-theme", darkMode ? "dark" : "light");
    } catch {
      // ignore storage errors
    }
  }, [darkMode]);

  useEffect(() => {
    const bootstrap = async () => {
      try {
        const [h, ants, cats, subs, lrn, des] = await Promise.all([
          api.health(),
          api.antennas(),
          api.formulas(),
          api.substrates(),
          api.learning(),
          api.designs(),
        ]);
        setApiStatus(`Online (${h.service})`);
        setAntennas(ants);
        setCategories(cats);
        setSubstrates(subs);
        setLearning(lrn);
        setSavedDesigns(des);
      } catch (e: any) {
        setApiStatus(`Offline (${e.message})`);
      }
    };
    void bootstrap();
  }, []);

  const totalFormulas = useMemo(
    () => categories.reduce((acc, c) => acc + c.formulas.length, 0),
    [categories]
  );

  const navigateTo = (sec: NavSection, antId?: string) => {
    if (antId) setSelectedAntenna(antId);
    setSection(sec);
    setMobileOpen(false);
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform bg-navy-900 text-slate-100 transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-navy-700 px-5 py-4">
          <div>
            <div className="text-base font-bold tracking-tight text-white">AntennaLab Pro</div>
            <div className="text-[11px] font-medium text-teal-400">RF & Antenna Engineering</div>
          </div>
          <button onClick={() => setMobileOpen(false)} className="lg:hidden text-slate-300">
            <X className="h-5 w-5" />
          </button>
        </div>
        <nav className="space-y-1 p-3">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = section === id;
            return (
              <button
                key={id}
                onClick={() => navigateTo(id)}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium transition ${
                  active
                    ? "bg-teal-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-navy-800 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:px-8">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} className="rounded-lg border border-slate-200 p-1.5 lg:hidden">
              <Menu className="h-5 w-5 text-navy-800" />
            </button>
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {NAV_ITEMS.find((n) => n.id === section)?.label}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setDarkMode((d) => !d)}
              className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] font-semibold text-navy-800 hover:border-teal-500"
              title="Toggle Dark / Light Theme"
              aria-label="Toggle theme"
            >
              {darkMode ? <Sun className="h-3.5 w-3.5 text-amber-400" /> : <Moon className="h-3.5 w-3.5 text-navy-700" />}
              <span>{darkMode ? "Light" : "Dark"}</span>
            </button>
            <span className="rounded-full bg-navy-50 px-3 py-1 text-[11px] font-semibold text-navy-800">
              API: {apiStatus}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">
          {section === "dashboard" && (
            <DashboardView
              antennas={antennas}
              formulaCount={totalFormulas}
              savedDesigns={savedDesigns}
              onNavigate={navigateTo}
            />
          )}
          {section === "library" && (
            <AntennaLibraryView
              antennas={antennas}
              filterCategory="all"
              onOpenCalculator={(id) => navigateTo("calculator", id)}
              onOpenPattern={(id) => navigateTo("patterns", id)}
            />
          )}
          {section === "omni" && (
            <AntennaLibraryView
              antennas={antennas}
              filterCategory="omnidirectional"
              onOpenCalculator={(id) => navigateTo("calculator", id)}
              onOpenPattern={(id) => navigateTo("patterns", id)}
            />
          )}
          {section === "dir" && (
            <AntennaLibraryView
              antennas={antennas}
              filterCategory="directional"
              onOpenCalculator={(id) => navigateTo("calculator", id)}
              onOpenPattern={(id) => navigateTo("patterns", id)}
            />
          )}
          {section === "formulas" && <FormulaLibraryView categories={categories} />}
          {section === "calculator" && (
            <CalculatorView antennas={antennas} initialAntennaId={selectedAntenna} defaultZ0={defaultZ0} />
          )}
          {section === "patterns" && <PatternView initialType={selectedAntenna} />}
          {section === "link_budget" && <LinkBudgetView />}
          {section === "pcb_design" && <PcbDesignView substrates={substrates} />}
          {section === "learning" && <LearningView learning={learning} />}
          {section === "reports" && <ReportsView antennas={antennas} />}
          {section === "settings" && (
            <SettingsView defaultZ0={defaultZ0} setDefaultZ0={setDefaultZ0} apiStatus={apiStatus} />
          )}
        </main>
      </div>
    </div>
  );
}
