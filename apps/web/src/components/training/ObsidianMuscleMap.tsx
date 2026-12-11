"use client";

import React, { useState } from "react";

const MUSCLE_ZONES = [
  { id: "chest", label: "Chest", view: "front", sets: 12, fatigue: 0.78, x: 75, y: 68, w: 50, h: 24 },
  { id: "front_delts", label: "Delts", view: "front", sets: 10, fatigue: 0.62, x: 52, y: 58, w: 20, h: 20 },
  { id: "quads", label: "Quads", view: "front", sets: 14, fatigue: 0.85, x: 74, y: 146, w: 52, h: 52 },
  { id: "lats", label: "Lats", view: "back", sets: 13, fatigue: 0.74, x: 68, y: 74, w: 64, h: 38 },
  { id: "glutes", label: "Glutes", view: "back", sets: 10, fatigue: 0.55, x: 74, y: 120, w: 52, h: 26 },
  { id: "hamstrings", label: "Hamstrings", view: "back", sets: 9, fatigue: 0.48, x: 74, y: 150, w: 52, h: 46 },
];

export function ObsidianMuscleMap({
  selectedMuscle,
  onSelectMuscle,
}: {
  selectedMuscle: string | null;
  onSelectMuscle: (muscle: string | null) => void;
}) {
  const [view, setView] = useState<"front" | "back">("front");
  const visible = MUSCLE_ZONES.filter((m) => m.view === view);

  const getFill = (fatigue: number, active: boolean) => {
    if (active) return "#E2F1FF";
    if (fatigue >= 0.75) return "rgba(245, 166, 35, 0.55)";
    if (fatigue >= 0.55) return "rgba(167, 139, 250, 0.45)";
    return "rgba(16, 185, 129, 0.42)";
  };

  return (
    <div className="obsidian-panel rounded-2xl p-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-widest text-white">
            Layer 1 · Obsidian Muscle Map
          </h3>
          <p className="text-[11px] text-obsidian-muted">Tap a muscle to filter exercises</p>
        </div>
        <div className="inline-flex rounded-lg border border-hairline bg-obsidian-void p-0.5 text-[11px]">
          {(["front", "back"] as const).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={`rounded-md px-2.5 py-0.5 uppercase ${
                view === v ? "bg-white/10 text-white" : "text-obsidian-muted"
              }`}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <svg viewBox="0 0 200 230" className="mx-auto my-3 h-56 w-48">
        {/* Minimalist monochrome silhouette */}
        <circle cx="100" cy="28" r="14" fill="rgba(255,255,255,0.06)" stroke="rgba(255,255,255,0.12)" />
        <rect x="66" y="48" width="68" height="76" rx="14" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.10)" />
        <rect x="72" y="128" width="24" height="86" rx="10" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.10)" />
        <rect x="104" y="128" width="24" height="86" rx="10" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.10)" />

        {visible.map((z) => {
          const isSelected = selectedMuscle === z.id;
          return (
            <g
              key={z.id}
              onClick={() => onSelectMuscle(isSelected ? null : z.id)}
              className="cursor-pointer transition-opacity hover:opacity-100"
            >
              <rect
                x={z.x}
                y={z.y}
                width={z.w}
                height={z.h}
                rx={6}
                fill={getFill(z.fatigue, isSelected)}
                stroke={isSelected ? "#E2F1FF" : "rgba(255,255,255,0.18)"}
              />
              <text
                x={z.x + z.w / 2}
                y={z.y + z.h / 2 + 3}
                textAnchor="middle"
                className="fill-white text-[8px] font-medium"
              >
                {z.label} ({z.sets}s)
              </text>
            </g>
          );
        })}
      </svg>

      {selectedMuscle && (
        <button
          onClick={() => onSelectMuscle(null)}
          className="w-full rounded-lg border border-hairline py-1.5 text-[11px] text-obsidian-muted hover:text-white"
        >
          Clear Filter ({selectedMuscle})
        </button>
      )}
    </div>
  );
}
