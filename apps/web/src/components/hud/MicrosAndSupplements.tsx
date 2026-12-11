"use client";

import React, { useMemo } from "react";
import { AlertTriangle, CheckCircle2, Circle, Pill } from "lucide-react";
import type { MicronutrientProfile, SupplementTiming } from "@aetheria/shared-types";
import { useAetheriaStore } from "@/store/useAetheriaStore";
import { MICRO_META } from "@/lib/formulas";
import { ProGate } from "@/components/billing/TrialTelemetryPill";

const BUCKET_LABELS: Record<SupplementTiming, string> = {
  morning_fasted: "Morning Fasted",
  with_meal: "With Meal",
  pre_post_workout: "Pre / Post-Workout",
  night: "Night Recovery",
};

export function MicrosAndSupplements() {
  const { meals, supplements, toggleSupplement } = useAetheriaStore();

  const mergedMicros = useMemo(() => {
    const keys = Object.keys(MICRO_META) as (keyof MicronutrientProfile)[];
    const totals: MicronutrientProfile = {
      vit_d3_iu: 0,
      vit_k2_mcg: 0,
      magnesium_mg: 0,
      zinc_mg: 0,
      iron_mg: 0,
      vit_b12_mcg: 0,
      vit_c_mg: 0,
      omega3_epa_dha_mg: 0,
      calcium_mg: 0,
      potassium_mg: 0,
      sodium_mg: 0,
      fiber_g: 0,
    };

    for (const m of meals) {
      for (const k of keys) {
        totals[k] += m.micros[k] ?? 0;
      }
    }
    for (const s of supplements) {
      if (!s.taken_today) continue;
      for (const k of keys) {
        totals[k] += s.micros_payload[k] ?? 0;
      }
    }
    return totals;
  }, [meals, supplements]);

  const keys = Object.keys(MICRO_META) as (keyof MicronutrientProfile)[];

  const cx = 140;
  const cy = 140;
  const maxR = 104;
  const polygonPoints = keys
    .map((k, idx) => {
      const angle = (Math.PI * 2 * idx) / keys.length - Math.PI / 2;
      const pct = Math.min(1.15, mergedMicros[k] / MICRO_META[k].rda);
      const r = pct * maxR;
      return `${cx + r * Math.cos(angle)},${cy + r * Math.sin(angle)}`;
    })
    .join(" ");

  const ulAlerts = keys.filter(
    (k) => MICRO_META[k].ul !== null && mergedMicros[k] > (MICRO_META[k].ul as number)
  );

  return (
    <ProGate featureTitle="12-Micronutrient Radar & Supplement Auto-Merge">
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="obsidian-panel rounded-2xl p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">12-Micronutrient Obsidian Radar</h2>
              <p className="text-xs text-obsidian-muted">
                Auto-merges whole foods + checked Supplement Timing Protocol dosages
              </p>
            </div>
            {ulAlerts.length > 0 && (
              <div className="flex items-center gap-1.5 rounded-full border border-signal-critical/40 bg-signal-critical/10 px-2.5 py-1 text-[11px] text-signal-critical">
                <AlertTriangle className="h-3.5 w-3.5" />
                UL Alert: {ulAlerts.length}
              </div>
            )}
          </div>

          <div className="mt-4 grid items-center gap-4 md:grid-cols-2">
            <svg viewBox="0 0 280 280" className="mx-auto h-64 w-64">
              {[0.33, 0.66, 1.0].map((ring) => (
                <circle
                  key={ring}
                  cx={cx}
                  cy={cy}
                  r={maxR * ring}
                  fill="none"
                  stroke="rgba(255,255,255,0.08)"
                  strokeDasharray={ring === 1 ? undefined : "3 3"}
                />
              ))}
              {keys.map((k, idx) => {
                const angle = (Math.PI * 2 * idx) / keys.length - Math.PI / 2;
                const x2 = cx + maxR * Math.cos(angle);
                const y2 = cy + maxR * Math.sin(angle);
                const lx = cx + (maxR + 18) * Math.cos(angle);
                const ly = cy + (maxR + 18) * Math.sin(angle);
                return (
                  <g key={k}>
                    <line x1={cx} y1={cy} x2={x2} y2={y2} stroke="rgba(255,255,255,0.06)" />
                    <text
                      x={lx}
                      y={ly}
                      textAnchor="middle"
                      dominantBaseline="middle"
                      className="fill-obsidian-muted text-[8px]"
                    >
                      {MICRO_META[k].label}
                    </text>
                  </g>
                );
              })}
              <polygon
                points={polygonPoints}
                fill="rgba(226, 241, 255, 0.16)"
                stroke="#E2F1FF"
                strokeWidth={1.6}
              />
            </svg>

            <div className="space-y-2">
              {keys.map((k) => {
                const meta = MICRO_META[k];
                const val = mergedMicros[k];
                const pct = Math.round((val / meta.rda) * 100);
                const overUl = meta.ul !== null && val > meta.ul;
                const formattedVal = meta.rda < 10 ? val.toFixed(1) : val.toFixed(0);
                return (
                  <div key={k} className="flex items-center justify-between text-xs">
                    <span className="text-obsidian-muted">{meta.label}</span>
                    <div className="telemetry-num flex items-center gap-2">
                      <span className="text-white">
                        {formattedVal} {meta.unit}
                      </span>
                      <span
                        className={`w-11 text-right text-[11px] ${
                          overUl
                            ? "text-signal-critical"
                            : pct >= 85
                              ? "text-signal-optimal"
                              : pct >= 45
                                ? "text-signal-carbs"
                                : "text-obsidian-muted"
                        }`}
                      >
                        {pct}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <div className="obsidian-panel rounded-2xl p-5 lg:col-span-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Pill className="h-4 w-4 text-signal-protein" />
            Supplement Timing Protocol
          </div>
          <p className="mt-1 text-xs text-obsidian-muted">
            Check off doses to auto-merge into your Micronutrient Radar
          </p>

          <div className="mt-4 space-y-4">
            {(Object.keys(BUCKET_LABELS) as SupplementTiming[]).map((bucket) => {
              const items = supplements.filter((s) => s.timing_bucket === bucket);
              if (items.length === 0) return null;
              return (
                <div key={bucket}>
                  <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-widest text-obsidian-muted">
                    {BUCKET_LABELS[bucket]}
                  </div>
                  <div className="space-y-1.5">
                    {items.map((item) => (
                      <button
                        key={item.id}
                        onClick={() => toggleSupplement(item.id)}
                        className={`flex w-full items-center justify-between rounded-xl border px-3 py-2.5 text-left transition ${
                          item.taken_today
                            ? "border-signal-optimal/35 bg-signal-optimal/10"
                            : "border-hairline bg-obsidian-void/60 hover:border-hairline-strong"
                        }`}
                      >
                        <div>
                          <div className="text-xs font-medium text-white">{item.name}</div>
                          <div className="telemetry-num text-[11px] text-obsidian-muted">
                            {item.dosage_label}
                          </div>
                        </div>
                        {item.taken_today ? (
                          <CheckCircle2 className="h-4 w-4 text-signal-optimal" />
                        ) : (
                          <Circle className="h-4 w-4 text-obsidian-ghost" />
                        )}
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </ProGate>
  );
}
