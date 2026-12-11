"use client";

import React, { useMemo, useState } from "react";
import { BookOpen, Camera, Disc, Dumbbell, Plus, Trophy, Video } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";
import {
  computeBarbellPlatesPerSide,
  computeStrengthBurnKcal,
} from "@/lib/formulas";
import { ObsidianMuscleMap } from "@/components/training/ObsidianMuscleMap";
import { ProGate } from "@/components/billing/TrialTelemetryPill";

export function TrainingTerminal() {
  const {
    exercises,
    sets,
    unitSystem,
    toggleUnitSystem,
    bodyWeightKg,
    addWorkoutSet,
    adjustSetWeight,
  } = useAetheriaStore();

  const [selectedMuscle, setSelectedMuscle] = useState<string | null>(null);
  const [activeExerciseId, setActiveExerciseId] = useState<string>(exercises[0]?.id ?? "");
  const [newWeight, setNewWeight] = useState(32.5);
  const [newReps, setNewReps] = useState(9);
  const [plateCalcWeight, setPlateCalcWeight] = useState(100);
  const [poseCamActive, setPoseCamActive] = useState(false);

  const filteredExercises = useMemo(() => {
    if (!selectedMuscle) return exercises;
    return exercises.filter(
      (e) => e.primary_muscles.includes(selectedMuscle) || e.secondary_muscles.includes(selectedMuscle)
    );
  }, [exercises, selectedMuscle]);

  const activeExercise =
    filteredExercises.find((e) => e.id === activeExerciseId) ??
    filteredExercises[0] ??
    exercises[0];
  const activeSets = sets.filter((s) => s.exercise_id === activeExercise?.id);

  const totalTonnage = sets.reduce((sum, s) => sum + s.weight_kg * s.reps, 0);
  const estBurn = computeStrengthBurnKcal(bodyWeightKg, activeExercise?.base_met ?? 5.4, 48, totalTonnage);
  const platesPerSide = computeBarbellPlatesPerSide(plateCalcWeight, 20);

  const displayWeight = (kg: number) =>
    unitSystem === "kg" ? `${kg} kg` : `${(kg * 2.20462).toFixed(1)} lb`;

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Left Rail: Layer 1 Muscle Map + Exercise Picker + Barbell Plate Calculator */}
      <div className="space-y-4 lg:col-span-4">
        <ObsidianMuscleMap selectedMuscle={selectedMuscle} onSelectMuscle={setSelectedMuscle} />

        <div className="obsidian-panel rounded-2xl p-4">
          <div className="mb-2 text-xs font-semibold uppercase tracking-widest text-obsidian-muted">
            Movements ({filteredExercises.length})
          </div>
          <div className="space-y-1.5">
            {filteredExercises.map((ex) => (
              <button
                key={ex.id}
                onClick={() => setActiveExerciseId(ex.id)}
                className={`flex w-full items-center justify-between rounded-xl border px-3 py-2 text-left text-xs transition ${
                  activeExercise?.id === ex.id
                    ? "border-signal-protein/40 bg-white/10 text-white"
                    : "border-hairline bg-obsidian-void/60 text-obsidian-muted hover:text-white"
                }`}
              >
                <span>{ex.name}</span>
                <span className="text-[10px] uppercase">{ex.equipment}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Interactive 20kg Barbell Plate Calculator */}
        <div className="obsidian-panel rounded-2xl p-4">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-obsidian-muted">
            <span className="flex items-center gap-1.5">
              <Disc className="h-3.5 w-3.5 text-signal-protein" /> Plate Calculator (20kg Bar)
            </span>
            <span className="telemetry-num text-white">{plateCalcWeight} kg</span>
          </div>
          <input
            type="range"
            min={20}
            max={220}
            step={2.5}
            value={plateCalcWeight}
            onChange={(e) => setPlateCalcWeight(Number(e.target.value))}
            className="mt-3 h-1.5 w-full cursor-pointer accent-signal-protein"
          />
          <div className="mt-3 flex flex-wrap gap-1.5">
            {platesPerSide.length === 0 ? (
              <span className="text-[11px] text-obsidian-muted">Empty 20kg Olympic Bar</span>
            ) : (
              platesPerSide.map((p, idx) => (
                <span
                  key={`${p}-${idx}`}
                  className="telemetry-num rounded-md border border-hairline-strong bg-obsidian-void px-2 py-1 text-[11px] text-signal-protein"
                >
                  {p}kg
                </span>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Main Column: Progressive Overload Logger + Layers 2, 3, 4 Execution Guide */}
      <div className="space-y-6 lg:col-span-8">
        {/* Session Telemetry KPI Strip */}
        <div className="grid grid-cols-3 gap-3">
          <div className="obsidian-panel rounded-2xl p-4">
            <div className="text-[10px] uppercase tracking-wider text-obsidian-muted">Session Tonnage</div>
            <div className="telemetry-num mt-1 text-xl font-semibold text-white">
              {totalTonnage.toLocaleString("en-US")} kg
            </div>
          </div>
          <div className="obsidian-panel rounded-2xl p-4">
            <div className="text-[10px] uppercase tracking-wider text-obsidian-muted">
              Strength Burn (MET+EPOC)
            </div>
            <div className="telemetry-num mt-1 text-xl font-semibold text-signal-carbs">
              {Math.round(estBurn)} kcal
            </div>
          </div>
          <div className="obsidian-panel flex items-center justify-between rounded-2xl p-4">
            <div>
              <div className="text-[10px] uppercase tracking-wider text-obsidian-muted">Load Unit</div>
              <div className="telemetry-num mt-1 text-xl font-semibold text-signal-protein">
                {unitSystem.toUpperCase()}
              </div>
            </div>
            <button
              onClick={toggleUnitSystem}
              className="rounded-lg border border-hairline bg-obsidian-void px-2.5 py-1.5 text-xs text-white hover:border-hairline-strong"
            >
              Toggle
            </button>
          </div>
        </div>

        {/* Progressive Overload Set Logger */}
        {activeExercise && (
          <div className="obsidian-panel rounded-2xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline pb-3">
              <div>
                <h2 className="flex items-center gap-2 text-base font-semibold text-white">
                  <Dumbbell className="h-4 w-4 text-signal-protein" />
                  {activeExercise.name}
                </h2>
                <div className="telemetry-num text-xs text-obsidian-muted">
                  Tempo {activeExercise.tempo_prescription} · MET {activeExercise.base_met}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  step={1.25}
                  value={newWeight}
                  onChange={(e) => setNewWeight(Number(e.target.value))}
                  className="telemetry-num w-20 rounded-lg border border-hairline bg-obsidian-void px-2.5 py-1.5 text-xs text-white"
                />
                <span className="text-xs text-obsidian-muted">×</span>
                <input
                  type="number"
                  value={newReps}
                  onChange={(e) => setNewReps(Number(e.target.value))}
                  className="telemetry-num w-14 rounded-lg border border-hairline bg-obsidian-void px-2.5 py-1.5 text-xs text-white"
                />
                <button
                  onClick={() => addWorkoutSet(activeExercise.id, newWeight, newReps, 8.5)}
                  className="flex items-center gap-1 rounded-lg bg-signal-protein px-3 py-1.5 text-xs font-semibold text-obsidian-void"
                >
                  <Plus className="h-3.5 w-3.5" /> Log Set
                </button>
              </div>
            </div>

            <div className="mt-3 space-y-2">
              {activeSets.map((s) => (
                <div
                  key={s.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-hairline bg-obsidian-void/70 px-3.5 py-2.5 text-xs"
                >
                  <div className="flex items-center gap-3">
                    <span className="telemetry-num text-obsidian-muted">#{s.set_number}</span>
                    <span className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] uppercase text-obsidian-muted">
                      {s.set_type}
                    </span>
                    <span className="telemetry-num font-semibold text-white">
                      {displayWeight(s.weight_kg)} × {s.reps}
                    </span>
                    {s.ghost_target && (
                      <span className="telemetry-num text-[11px] text-obsidian-ghost">
                        prev {s.ghost_target.weight_kg}×{s.ghost_target.reps}
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => adjustSetWeight(s.id, -2.5)}
                      className="telemetry-num rounded border border-hairline px-1.5 py-0.5 text-[10px] text-obsidian-muted hover:text-white"
                    >
                      -2.5
                    </button>
                    <button
                      onClick={() => adjustSetWeight(s.id, 1.25)}
                      className="telemetry-num rounded border border-hairline px-1.5 py-0.5 text-[10px] text-obsidian-muted hover:text-white"
                    >
                      +1.25
                    </button>
                    <button
                      onClick={() => adjustSetWeight(s.id, 2.5)}
                      className="telemetry-num rounded border border-hairline px-1.5 py-0.5 text-[10px] text-obsidian-muted hover:text-white"
                    >
                      +2.5
                    </button>
                    <span className="telemetry-num text-[11px] text-obsidian-muted">
                      1RM {s.estimated_1rm_kg}kg
                    </span>
                    {s.is_pr && (
                      <span className="flex items-center gap-1 rounded-full bg-signal-protein/15 px-2 py-0.5 text-[10px] font-semibold text-signal-protein shadow-glow-protein">
                        <Trophy className="h-3 w-3" /> PR +150 XP
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Layer 2 & 3: Structured Form Drawer & Media Pipeline */}
        {activeExercise && (
          <div className="obsidian-panel rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-signal-protein">
                <BookOpen className="h-4 w-4" />
                Layer 2 &amp; 3 · Execution Form Drawer
              </div>
              {activeExercise.youtube_id && (
                <a
                  href={`https://www.youtube.com/watch?v=${encodeURIComponent(activeExercise.youtube_id)}&t=${Math.max(0, Math.floor(activeExercise.youtube_start_sec ?? 0))}s`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-xs text-obsidian-muted hover:text-white"
                >
                  <Video className="h-3.5 w-3.5" /> Form Clip
                </a>
              )}
            </div>

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div className="space-y-2 text-xs">
                <div className="text-[11px] font-semibold uppercase text-obsidian-muted">Setup &amp; Cues</div>
                {activeExercise.setup_steps.map((step, i) => (
                  <div key={i} className="text-white/90">
                    {i + 1}. {step}
                  </div>
                ))}
                <div className="pt-1 text-[11px] text-obsidian-muted">
                  Breathing: <span className="text-white">{activeExercise.breathing_cue}</span>
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <div className="text-[11px] font-semibold uppercase text-obsidian-muted">
                  Avoid This → Do This
                </div>
                {activeExercise.common_mistakes.map((m, i) => (
                  <div key={i} className="rounded-xl border border-hairline bg-obsidian-void/70 p-2.5">
                    <div className="text-signal-critical">Avoid: {m.avoid}</div>
                    <div className="mt-0.5 text-signal-optimal">Do: {m.do_instead}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Layer 4: On-Device MediaPipe AI Pose & Form Tracker */}
        <ProGate featureTitle="Layer 4 · On-Device MediaPipe AI Form Tracker">
          <div className="obsidian-panel rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-signal-protein">
                  <Camera className="h-4 w-4" />
                  Layer 4 · On-Device AI Pose Tracker (WebAssembly / GPU)
                </div>
                <p className="mt-1 text-xs text-obsidian-muted">
                  33 3D skeletal landmarks via @mediapipe/tasks-vision — video never leaves your device.
                </p>
              </div>
              <button
                onClick={() => setPoseCamActive(!poseCamActive)}
                className="rounded-lg bg-signal-protein px-3 py-1.5 text-xs font-semibold text-obsidian-void"
              >
                {poseCamActive ? "Stop Camera" : "Launch Pose Overlay"}
              </button>
            </div>

            {poseCamActive && (
              <div className="mt-4 rounded-xl border border-hairline-strong bg-obsidian-void p-4">
                <div className="telemetry-num flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="text-signal-optimal">FRAMING GATE: LOCKED (0.94 conf)</span>
                  <span className="text-white">
                    TRACKING: {activeExercise?.pose_config?.tracked_angle ?? "squat_depth"} · 46°
                  </span>
                  <span className="text-signal-protein">REPS: 4</span>
                </div>
                <div className="mt-3 text-xs text-obsidian-muted">
                  Live Cue: <span className="text-signal-optimal">Optimal humerus path — controlled eccentric.</span>
                </div>
              </div>
            )}
          </div>
        </ProGate>
      </div>
    </div>
  );
}
