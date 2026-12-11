"use client";

import React from "react";
import { Check, Sliders } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";

const MATRIX = [
  { area: "Food & Exercise Logging", free: "Unlimited manual, raw/cooked math, kg×reps, SVG cues", pro: "Everything in Free + AI Voice/NLP & AI Vision Scanner" },
  { area: "AI Coaching & Pose Vision", free: "Locked (previewable sample)", pro: "Smart Macro Solver, AI Overload Coach, On-Device MediaPipe Pose" },
  { area: "Micros & Supplements", free: "Calories, Macros, Hydration", pro: "12-Micronutrient Radar, 7-Day Heatmap, Supplement Auto-Merge" },
  { area: "Presets & Analytics", free: "1 Day Preset, 1 Workout Split, 7-day history", pro: "Unlimited Presets/Splits, 1RM Trends, Muscle Heatmap, Export" },
  { area: "Cloud & Wearables", free: "Single-device IndexedDB local storage", pro: "Real-Time Cloud Sync + Apple Health & Health Connect Sync" },
];

export default function BillingPage() {
  const { entitlement, simulateBillingState, setDevBillingOpen } = useAetheriaStore();

  return (
    <div className="space-y-6">
      <div className="obsidian-panel flex flex-wrap items-center justify-between gap-4 rounded-2xl p-6">
        <div>
          <div className="text-xs uppercase tracking-widest text-signal-protein">
            14-Day Reverse Trial &amp; Unified Entitlements
          </div>
          <h1 className="mt-1 text-xl font-semibold text-white">
            Current Plan: <span className="telemetry-num uppercase">{entitlement.tier}</span>
          </h1>
          <p className="mt-1 text-xs text-obsidian-muted">
            Zero-card 14-day Pro access at signup. Downgrading on Day 15 never deletes historical logs.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => setDevBillingOpen(true)}
            className="flex items-center gap-1.5 rounded-xl border border-hairline px-3.5 py-2 text-xs text-white hover:border-hairline-strong"
          >
            <Sliders className="h-3.5 w-3.5" /> Open Dev Billing Simulator
          </button>
          <button
            onClick={() => simulateBillingState("pro_annual")}
            className="rounded-xl bg-signal-protein px-4 py-2 text-xs font-semibold text-obsidian-void"
          >
            Activate Pro Annual
          </button>
        </div>
      </div>

      <div className="obsidian-panel overflow-hidden rounded-2xl">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-hairline bg-obsidian-void/80 text-[11px] uppercase tracking-wider text-obsidian-muted">
            <tr>
              <th className="px-4 py-3">Feature Area</th>
              <th className="px-4 py-3">Free Tier (Forever)</th>
              <th className="px-4 py-3 text-signal-protein">Pro (Active / Reverse Trial)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-hairline">
            {MATRIX.map((row) => (
              <tr key={row.area}>
                <td className="px-4 py-3 font-medium text-white">{row.area}</td>
                <td className="px-4 py-3 text-obsidian-muted">{row.free}</td>
                <td className="px-4 py-3 text-white">
                  <span className="inline-flex items-center gap-1.5">
                    <Check className="h-3.5 w-3.5 text-signal-optimal" />
                    {row.pro}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
