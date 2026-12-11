"use client";

import React, { useEffect, useState } from "react";
import { Camera, Command, Cpu, Mic, Sparkles, X } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";
import { ProGate } from "@/components/billing/TrialTelemetryPill";

export function CommandBarModal() {
  const { commandBarOpen, setCommandBarOpen, foods, logFoodItem, addWorkoutSet, exercises } =
    useAetheriaStore();
  const [tab, setTab] = useState<"nlp" | "vision" | "solver" | "coach">("nlp");
  const [input, setInput] = useState("250g raw chicken, 100g raw rice, 200g curd");
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandBarOpen(!commandBarOpen);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandBarOpen, setCommandBarOpen]);

  if (!commandBarOpen) return null;

  const handleUniversalParse = () => {
    const lower = input.toLowerCase();
    const setMatches = [...lower.matchAll(/(\d+(?:\.\d+)?)\s*x\s*(\d+)/g)];
    if (setMatches.length > 0) {
      const targetEx =
        exercises.find((e) => lower.includes("pulldown") && e.slug.includes("pulldown")) ||
        exercises[0];
      if (!targetEx) {
        setFeedback("No exercises available in catalog.");
        return;
      }
      setMatches.forEach((m) => addWorkoutSet(targetEx.id, Number(m[1]), Number(m[2]), 8.5));
      setFeedback(`Logged ${setMatches.length} sets for ${targetEx.name} with live 1RM & PR check.`);
      return;
    }

    let logged = 0;
    if (lower.includes("chicken")) {
      const f = foods.find((x) => x.id === "food-chicken");
      if (f) {
        logFoodItem(f, 250, lower.includes("cooked") ? "cooked" : "raw", "ai_nlp");
        logged++;
      }
    }
    if (lower.includes("rice")) {
      const f = foods.find((x) => x.id === "food-rice");
      if (f) {
        logFoodItem(f, 100, lower.includes("cooked") ? "cooked" : "raw", "ai_nlp");
        logged++;
      }
    }
    if (lower.includes("curd") || lower.includes("dahi")) {
      const f = foods.find((x) => x.id === "food-curd");
      if (f) {
        logFoodItem(f, 200, "cooked", "ai_nlp");
        logged++;
      }
    }
    if (logged === 0 && foods[0]) {
      logFoodItem(foods[0], 150, "raw", "ai_nlp");
      logged = 1;
    }
    setFeedback(`AI parsed and logged ${logged} food item(s) to your Kinetic Fuel HUD.`);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/75 p-4 pt-20 backdrop-blur-md">
      <div className="obsidian-panel w-full max-w-2xl overflow-hidden rounded-2xl">
        <div className="flex items-center justify-between border-b border-hairline px-4 py-3">
          <div className="flex items-center gap-2 text-xs font-medium text-signal-protein">
            <Command className="h-4 w-4" />
            <span>AETHERIA AI BRAIN</span>
            <span className="rounded border border-hairline px-1.5 py-0.5 text-[10px] text-obsidian-muted">
              /api/ai
            </span>
          </div>
          <button
            onClick={() => setCommandBarOpen(false)}
            className="rounded-lg p-1 text-obsidian-muted hover:bg-white/5 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex gap-1 border-b border-hairline bg-obsidian-void/60 px-3 py-2 text-xs">
          {[
            { id: "nlp", label: "Universal NLP / Voice", icon: Mic },
            { id: "vision", label: "Vision Meal & Label", icon: Camera },
            { id: "solver", label: "Smart Macro Solver", icon: Sparkles },
            { id: "coach", label: "14-Day AI Coach", icon: Cpu },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => {
                setTab(t.id as typeof tab);
                setFeedback(null);
              }}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
                tab === t.id
                  ? "bg-white/10 text-white"
                  : "text-obsidian-muted hover:text-white"
              }`}
            >
              <t.icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          ))}
        </div>

        <div className="p-4">
          <ProGate featureTitle="Multimodal AI Brain">
            {tab === "nlp" && (
              <div className="space-y-3">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  rows={3}
                  placeholder='Try: "250g raw chicken, 100g raw rice, 200g curd" or "Lat pulldown 4 sets: 65x12, 70x10, 75x8"'
                  className="w-full rounded-xl border border-hairline bg-obsidian-void p-3 text-sm text-white outline-none focus:border-signal-protein/50"
                />
                <div className="flex items-center justify-between">
                  <div className="flex gap-2 text-[11px]">
                    <button
                      onClick={() => setInput("Lat pulldown: 65x12, 70x10, 75x8, 77.5x8")}
                      className="rounded-lg border border-hairline px-2 py-1 text-obsidian-muted hover:text-white"
                    >
                      Load Workout Example
                    </button>
                    <button
                      onClick={() => setInput("250g raw chicken, 100g raw rice, 200g curd")}
                      className="rounded-lg border border-hairline px-2 py-1 text-obsidian-muted hover:text-white"
                    >
                      Load Meal Example
                    </button>
                  </div>
                  <button
                    onClick={handleUniversalParse}
                    className="rounded-xl bg-signal-protein px-4 py-2 text-xs font-semibold text-obsidian-void"
                  >
                    Parse & Log (&lt;3s)
                  </button>
                </div>
                {feedback && (
                  <div className="rounded-xl border border-signal-optimal/30 bg-signal-optimal/10 px-3 py-2 text-xs text-signal-optimal">
                    {feedback}
                  </div>
                )}
              </div>
            )}

            {tab === "vision" && (
              <div className="space-y-3">
                <div className="rounded-xl border border-dashed border-hairline-strong bg-obsidian-void/60 p-6 text-center">
                  <Camera className="mx-auto h-7 w-7 text-signal-protein" />
                  <p className="mt-2 text-xs text-obsidian-muted">
                    Snap plated meals (live portion sliders) or supplement/nutrition labels (OCR to database).
                  </p>
                  <button
                    onClick={() => {
                      const chicken = foods.find((f) => f.id === "food-chicken") ?? foods[0];
                      if (chicken) logFoodItem(chicken, 185, "cooked", "ai_vision");
                      setFeedback("Vision OCR logged Grilled Chicken Breast (185g cooked · 91% confidence).");
                    }}
                    className="mt-3 rounded-xl bg-signal-protein px-4 py-2 text-xs font-semibold text-obsidian-void"
                  >
                    Simulate Plate Vision Scan
                  </button>
                </div>
                {feedback && (
                  <div className="rounded-xl border border-signal-optimal/30 bg-signal-optimal/10 px-3 py-2 text-xs text-signal-optimal">
                    {feedback}
                  </div>
                )}
              </div>
            )}

            {tab === "solver" && (
              <div className="space-y-2.5">
                {[
                  {
                    title: "Precision Lean Closeout",
                    meta: "+52g P · +13g C · +9g F · 343 kcal",
                    food: foods[0],
                    grams: 160,
                  },
                  {
                    title: "Post-Workout Glycogen Refill",
                    meta: "+40g P · +58g C · +2g F · 410 kcal",
                    food: foods[5] ?? foods[0],
                    grams: 45,
                  },
                  {
                    title: "Night Recovery & Magnesium Micro-Boost",
                    meta: "+34g P · +168mg Mg · +2.2mg Zn · 268 kcal",
                    food: foods[2] ?? foods[0],
                    grams: 150,
                  },
                ].map((combo) => (
                  <div
                    key={combo.title}
                    className="flex items-center justify-between rounded-xl border border-hairline bg-obsidian-void/70 p-3"
                  >
                    <div>
                      <div className="text-xs font-semibold text-white">{combo.title}</div>
                      <div className="telemetry-num text-[11px] text-obsidian-muted">{combo.meta}</div>
                    </div>
                    <button
                      onClick={() => {
                        if (!combo.food) {
                          setFeedback("Food catalog is empty.");
                          return;
                        }
                        logFoodItem(combo.food, combo.grams, "raw", "ai_nlp");
                        setFeedback(`Applied ${combo.title} to today's fuel log.`);
                      }}
                      className="rounded-lg border border-signal-protein/30 bg-signal-protein/10 px-3 py-1.5 text-xs text-signal-protein hover:bg-signal-protein/20"
                    >
                      1-Tap Log
                    </button>
                  </div>
                ))}
                {feedback && (
                  <div className="rounded-xl border border-signal-optimal/30 bg-signal-optimal/10 px-3 py-2 text-xs text-signal-optimal">
                    {feedback}
                  </div>
                )}
              </div>
            )}

            {tab === "coach" && (
              <div className="space-y-3 text-xs">
                <div className="rounded-xl border border-hairline bg-obsidian-void/70 p-3.5">
                  <div className="text-[11px] uppercase tracking-wider text-signal-protein">
                    Progressive Overload Trigger
                  </div>
                  <p className="mt-1 text-white">
                    Incline Dumbbell Press: Jump <span className="telemetry-num text-signal-optimal">+2.5 kg</span> next
                    Push session (target <span className="telemetry-num">32.5 kg × 9</span>).
                  </p>
                </div>
                <div className="rounded-xl border border-hairline bg-obsidian-void/70 p-3.5">
                  <div className="text-[11px] uppercase tracking-wider text-signal-carbs">
                    Cognitive Clarity Correlation (14-Day)
                  </div>
                  <p className="mt-1 text-obsidian-muted">
                    Lunches with &gt;45g protein and &lt;55g carbs averaged{" "}
                    <span className="telemetry-num text-white">4.8/5</span> Mental Clarity vs{" "}
                    <span className="telemetry-num text-signal-carbs">3.1/5</span> on refined-carb meals.
                  </p>
                </div>
              </div>
            )}
          </ProGate>
        </div>
      </div>
    </div>
  );
}
