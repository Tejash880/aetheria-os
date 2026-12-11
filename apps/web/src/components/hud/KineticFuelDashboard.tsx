"use client";

import React, { useMemo } from "react";
import { motion } from "framer-motion";
import { Award, Brain, Flame, Layers, Plus, Sparkles, Zap } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";
import {
  computeEatBackCalories,
  computeStrengthBurnKcal,
  snapPortionGrams,
} from "@/lib/formulas";

function LiquidMacroVessel({
  label,
  current,
  target,
  color,
  glowClass,
}: {
  label: string;
  current: number;
  target: number;
  color: string;
  glowClass: string;
}) {
  const pct = Math.min(100, Math.round((current / Math.max(target, 1)) * 100));
  return (
    <div className="obsidian-panel relative flex flex-col justify-between overflow-hidden rounded-2xl p-4">
      <div className="relative z-10 flex items-center justify-between text-xs">
        <span className="uppercase tracking-wider text-obsidian-muted">{label}</span>
        <span className="telemetry-num text-white">{pct}%</span>
      </div>

      <div className="relative z-10 my-4">
        <div className="telemetry-num text-2xl font-semibold text-white">
          {Math.round(current)}
          <span className="text-sm text-obsidian-muted"> / {target}g</span>
        </div>
      </div>

      {/* Physics-reactive liquid fill bar */}
      <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-obsidian-void">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ type: "spring", stiffness: 120, damping: 18 }}
          style={{ backgroundColor: color }}
          className={`h-full rounded-full ${glowClass}`}
        />
      </div>
    </div>
  );
}

export function KineticFuelDashboard() {
  const {
    meals,
    foods,
    sets,
    targetCalories,
    targetProteinG,
    targetCarbsG,
    targetFatsG,
    bodyWeightKg,
    wearableBurnKcal,
    eatBackMode,
    setEatBackMode,
    streakDays,
    updateMealQuantity,
    rateMealTelemetry,
    applyDayPreset,
    logFoodItem,
    setCommandBarOpen,
  } = useAetheriaStore();

  const totals = useMemo(() => {
    return meals.reduce(
      (acc, m) => ({
        kcal: acc.kcal + m.kcal,
        protein: acc.protein + m.protein_g,
        carbs: acc.carbs + m.carbs_g,
        fats: acc.fats + m.fats_g,
      }),
      { kcal: 0, protein: 0, carbs: 0, fats: 0 }
    );
  }, [meals]);

  const tonnageKg = useMemo(
    () => sets.reduce((sum, s) => sum + s.weight_kg * s.reps, 0),
    [sets]
  );
  const strengthBurn = computeStrengthBurnKcal(bodyWeightKg, 5.4, 48, tonnageKg, true, 8.5);
  const totalExerciseBurn = strengthBurn + wearableBurnKcal;
  const eatBackBonus = computeEatBackCalories(totalExerciseBurn, eatBackMode);
  const effectiveTargetKcal = targetCalories + eatBackBonus;

  const proteinPct = Math.min(100, Math.round((totals.protein / Math.max(targetProteinG, 1)) * 100));
  const fuelScore = Math.min(
    100,
    Math.round(proteinPct * 0.55 + Math.min(100, (totals.kcal / effectiveTargetKcal) * 100) * 0.45)
  );

  return (
    <div className="space-y-6">
      {/* Top Telemetry Row: RPG Protein Boss Bar + Fuel Score + Net Energy Sync */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="obsidian-panel rounded-2xl p-5 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="flex items-center gap-2 text-xs uppercase tracking-widest text-obsidian-muted">
                <Flame className="h-3.5 w-3.5 text-signal-protein" />
                Protein Boss Bar
              </div>
              <div className="telemetry-num mt-1 text-2xl font-semibold text-white">
                {totals.protein.toFixed(1)}g{" "}
                <span className="text-sm text-obsidian-muted">/ {targetProteinG}g Target</span>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <div className="rounded-xl border border-hairline bg-obsidian-void px-3 py-1.5 text-right">
                <div className="text-[10px] uppercase tracking-wider text-obsidian-muted">Fuel Score</div>
                <div className="telemetry-num text-sm font-semibold text-signal-optimal">
                  {fuelScore} / 100
                </div>
              </div>
              <div className="rounded-xl border border-hairline bg-obsidian-void px-3 py-1.5 text-right">
                <div className="text-[10px] uppercase tracking-wider text-obsidian-muted">Rank · Streak</div>
                <div className="telemetry-num flex items-center gap-1 text-sm font-semibold text-signal-protein">
                  <Award className="h-3.5 w-3.5" />
                  APEX · {streakDays}D
                </div>
              </div>
            </div>
          </div>

          {/* Boss Bar with 50% / 75% / 100% milestones */}
          <div className="relative mt-5 h-4 overflow-hidden rounded-full border border-hairline bg-obsidian-void">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${proteinPct}%` }}
              transition={{ type: "spring", stiffness: 110, damping: 18 }}
              className="h-full bg-gradient-to-r from-white/70 to-signal-protein shadow-glow-protein"
            />
            {[50, 75].map((mark) => (
              <div
                key={mark}
                style={{ left: `${mark}%` }}
                className="absolute inset-y-0 w-px bg-obsidian-void/80"
              />
            ))}
          </div>
          <div className="telemetry-num mt-1.5 flex justify-between text-[10px] text-obsidian-muted">
            <span>0%</span>
            <span>50% BASELINE</span>
            <span>75% ANABOLIC</span>
            <span className="text-signal-protein">100% BOSS CLEARED</span>
          </div>
        </div>

        {/* Bi-Directional Net Energy Sync Card */}
        <div className="obsidian-panel flex flex-col justify-between rounded-2xl p-5">
          <div>
            <div className="flex items-center justify-between text-xs uppercase tracking-wider text-obsidian-muted">
              <span>Net Energy Budget</span>
              <Zap className="h-3.5 w-3.5 text-signal-carbs" />
            </div>
            <div className="telemetry-num mt-2 text-2xl font-semibold text-white">
              {Math.round(totals.kcal)}{" "}
              <span className="text-sm text-obsidian-muted">/ {effectiveTargetKcal} kcal</span>
            </div>
            <div className="telemetry-num mt-1 text-[11px] text-obsidian-muted">
              Burn: {strengthBurn} strength + {wearableBurnKcal} wearable (+{eatBackBonus} eat-back)
            </div>
          </div>

          <div className="mt-4">
            <div className="mb-1.5 text-[10px] uppercase tracking-wider text-obsidian-muted">
              Eat Back Exercise Calories
            </div>
            <div className="grid grid-cols-3 gap-1 rounded-xl border border-hairline bg-obsidian-void p-1 text-xs">
              {(["off", "half_50", "full_100"] as const).map((mode) => (
                <button
                  key={mode}
                  onClick={() => setEatBackMode(mode)}
                  className={`rounded-lg py-1 text-[11px] font-medium transition ${
                    eatBackMode === mode
                      ? "bg-white/10 text-white"
                      : "text-obsidian-muted hover:text-white"
                  }`}
                >
                  {mode === "off" ? "Off" : mode === "half_50" ? "50%" : "100%"}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Liquid Macro Vessels */}
      <div className="grid gap-4 md:grid-cols-3">
        <LiquidMacroVessel
          label="Protein"
          current={totals.protein}
          target={targetProteinG}
          color="#E2F1FF"
          glowClass="shadow-glow-protein"
        />
        <LiquidMacroVessel
          label="Carbs"
          current={totals.carbs}
          target={targetCarbsG}
          color="#F5A623"
          glowClass="shadow-glow-carbs"
        />
        <LiquidMacroVessel
          label="Fats"
          current={totals.fats}
          target={targetFatsG}
          color="#A78BFA"
          glowClass="shadow-glow-fats"
        />
      </div>

      {/* One-Tap Day Presets & Quick Add Regional Library */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-hairline bg-obsidian-elevated/70 px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1.5 text-xs font-medium text-obsidian-muted">
            <Layers className="h-3.5 w-3.5" /> 1-Tap Day Presets:
          </span>
          <button
            onClick={() => applyDayPreset("non_veg_training")}
            className="rounded-lg border border-hairline bg-obsidian-void px-3 py-1.5 text-xs text-white hover:border-signal-protein/40"
          >
            + Non-Veg Training Day
          </button>
          <button
            onClick={() => applyDayPreset("veg_recovery")}
            className="rounded-lg border border-hairline bg-obsidian-void px-3 py-1.5 text-xs text-white hover:border-signal-fats/40"
          >
            + Veg Recovery Day
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => foods[3] && logFoodItem(foods[3], 200, "cooked", "manual")}
            className="flex items-center gap-1 rounded-lg border border-hairline px-3 py-1.5 text-xs text-obsidian-muted hover:text-white"
          >
            <Plus className="h-3.5 w-3.5" /> Dal Tadka (200g)
          </button>
          <button
            onClick={() => setCommandBarOpen(true)}
            className="flex items-center gap-1.5 rounded-lg bg-signal-protein px-3 py-1.5 text-xs font-semibold text-obsidian-void"
          >
            <Sparkles className="h-3.5 w-3.5" /> AI Voice / Vision Log
          </button>
        </div>
      </div>

      {/* Tactile Portion Sliders (Raw/Cooked Yield Engine) + 2-Sec Cognitive Telemetry */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-widest text-obsidian-muted">
            Today&apos;s Fuel Log · Magnetic Portion Sliders &amp; Raw/Cooked Yield
          </h2>
          <span className="text-[11px] text-obsidian-muted">Snaps at 25g / 50g / 100g</span>
        </div>

        {meals.map((meal) => (
          <div
            key={meal.id}
            className="obsidian-panel grid gap-4 rounded-2xl p-4 md:grid-cols-12 md:items-center"
          >
            <div className="md:col-span-4">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white">{meal.title}</span>
                <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-obsidian-muted">
                  {meal.source}
                </span>
              </div>
              <div className="telemetry-num mt-1 text-xs text-obsidian-muted">
                <span className="text-white">{meal.kcal} kcal</span> · P {meal.protein_g}g · C{" "}
                {meal.carbs_g}g · F {meal.fats_g}g
              </div>
            </div>

            {/* Raw vs Cooked Toggle + Magnetic Slider */}
            <div className="flex flex-col gap-2 md:col-span-5">
              <div className="flex items-center justify-between gap-2">
                <div className="inline-flex rounded-lg border border-hairline bg-obsidian-void p-0.5 text-[11px]">
                  {(["raw", "cooked"] as const).map((st) => (
                    <button
                      key={st}
                      onClick={() => updateMealQuantity(meal.id, meal.quantity_g, st)}
                      className={`rounded-md px-2.5 py-0.5 uppercase transition ${
                        meal.weight_state === st
                          ? "bg-white/10 text-signal-protein"
                          : "text-obsidian-muted hover:text-white"
                      }`}
                    >
                      {st}
                    </button>
                  ))}
                </div>
                <span className="telemetry-num text-xs text-white">{meal.quantity_g}g</span>
              </div>

              <input
                type="range"
                min={25}
                max={400}
                step={5}
                value={meal.quantity_g}
                onChange={(e) =>
                  updateMealQuantity(meal.id, snapPortionGrams(Number(e.target.value)), meal.weight_state)
                }
                className="h-1.5 w-full cursor-pointer accent-signal-protein"
              />
            </div>

            {/* 2-Second Post-Meal Cognitive & Energy Check-In */}
            <div className="flex flex-col items-end gap-1.5 md:col-span-3">
              <div className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-obsidian-muted">
                <Brain className="h-3 w-3 text-signal-fats" />
                Clarity / Energy
              </div>
              <div className="flex gap-1">
                {[1, 2, 3, 4, 5].map((score) => {
                  const active = (meal.clarity_score ?? 0) >= score;
                  return (
                    <button
                      key={score}
                      onClick={() => rateMealTelemetry(meal.id, score, score, 5)}
                      className={`telemetry-num h-6 w-6 rounded-md border text-[11px] transition ${
                        active
                          ? "border-signal-optimal/40 bg-signal-optimal/15 text-signal-optimal"
                          : "border-hairline bg-obsidian-void text-obsidian-muted hover:text-white"
                      }`}
                    >
                      {score}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
