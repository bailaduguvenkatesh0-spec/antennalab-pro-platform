import React, { useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";

interface LearningViewProps {
  learning: any;
}

export const LearningView: React.FC<LearningViewProps> = ({ learning }) => {
  const [openSolutions, setOpenSolutions] = useState<Record<string, boolean>>({});
  const [answers, setAnswers] = useState<Record<string, number>>({});

  if (!learning) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-navy-800">ECE Antenna Engineering Learning Centre</h2>
        <p className="text-sm text-slate-600">
          Structured progression from Beginner to Advanced RF design, numerical problems, interactive MCQs, Viva Q&A, labs, and exercises.
        </p>
      </div>

      {/* Levels */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {learning.levels.map((lvl: any) => (
          <div key={lvl.level} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <span className="rounded-full bg-navy-800 px-3 py-0.5 text-xs font-bold text-white">{lvl.level}</span>
            <p className="mt-3 text-sm font-medium text-slate-700">{lvl.summary}</p>
            <ul className="mt-3 list-disc space-y-1 pl-4 text-xs text-slate-600">
              {lvl.topics.map((t: string) => <li key={t}>{t}</li>)}
            </ul>
          </div>
        ))}
      </div>

      {/* Numerical Problems */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-base font-bold text-navy-800">Engineering Numerical Problems</h3>
        <div className="mt-4 space-y-3">
          {learning.numerical_problems.map((np: any) => (
            <div key={np.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="rounded bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-800">{np.level}</span>
                  <p className="mt-1 text-sm font-medium text-slate-800">{np.problem}</p>
                </div>
                <button
                  onClick={() => setOpenSolutions((s) => ({ ...s, [np.id]: !s[np.id] }))}
                  className="shrink-0 rounded-lg bg-navy-800 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  {openSolutions[np.id] ? "Hide Solution" : "Show Solution"}
                </button>
              </div>
              {openSolutions[np.id] && (
                <div className="mt-2 rounded-lg border border-teal-200 bg-white p-3 font-mono text-xs text-navy-900">
                  {np.solution}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* MCQs */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-base font-bold text-navy-800">Interactive Assessment Quiz (MCQs)</h3>
        <div className="mt-4 space-y-4">
          {learning.mcqs.map((q: any, qi: number) => {
            const chosen = answers[q.id];
            return (
              <div key={q.id} className="rounded-xl border border-slate-200 p-4">
                <p className="text-sm font-semibold text-navy-800">{qi + 1}. {q.question}</p>
                <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {q.options.map((opt: string, oi: number) => {
                    const isPicked = chosen === oi;
                    const isCorrect = oi === q.answer_index;
                    return (
                      <button
                        key={oi}
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: oi }))}
                        className={`flex items-center justify-between rounded-lg border px-3 py-2 text-left text-xs ${
                          chosen === undefined
                            ? "border-slate-200 hover:border-teal-500"
                            : isCorrect
                              ? "border-emerald-500 bg-emerald-50 font-semibold text-emerald-900"
                              : isPicked
                                ? "border-red-400 bg-red-50 text-red-900"
                                : "border-slate-200 opacity-70"
                        }`}
                      >
                        <span>{opt}</span>
                        {chosen !== undefined && isCorrect && <CheckCircle2 className="h-4 w-4 text-emerald-600" />}
                        {chosen !== undefined && isPicked && !isCorrect && <XCircle className="h-4 w-4 text-red-500" />}
                      </button>
                    );
                  })}
                </div>
                {chosen !== undefined && (
                  <p className="mt-2 text-xs text-slate-600"><strong>Explanation:</strong> {q.explanation}</p>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Viva, Labs, Exercises */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-base font-bold text-navy-800">Viva Voce Questions</h3>
          <div className="mt-3 space-y-3">
            {learning.viva_questions.map((v: any, idx: number) => (
              <div key={idx} className="rounded-lg bg-slate-50 p-3 text-xs">
                <div className="font-bold text-navy-800">Q: {v.q}</div>
                <div className="mt-1 text-slate-700">A: {v.a}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-base font-bold text-navy-800">Laboratory Experiments</h3>
            <div className="mt-3 space-y-2">
              {learning.lab_experiments.map((l: any) => (
                <div key={l.title} className="rounded-lg border border-slate-200 p-3 text-xs">
                  <div className="font-bold text-teal-800">{l.title}</div>
                  <div className="mt-1 text-slate-600">{l.objective}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-base font-bold text-navy-800">Design Exercises</h3>
            <div className="mt-3 space-y-2">
              {learning.design_exercises.map((ex: any) => (
                <div key={ex.title} className="rounded-lg bg-navy-50 p-3 text-xs">
                  <div className="font-bold text-navy-800">{ex.title}</div>
                  <div className="mt-1 text-navy-900">{ex.prompt}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
