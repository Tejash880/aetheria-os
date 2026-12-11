"use client";

import React from "react";
import { Sliders, X } from "lucide-react";
import { useAetheriaStore, type BillingPreset } from "@/store/useAetheriaStore";

const PRESETS: { id: BillingPreset; label: string; desc: string }[] = [
  { id: "pro_trial_day1", label: "Pro Trial · Day 1", desc: "14 days left, full Pro unlocked" },
  { id: "pro_trial_day11", label: "Pro Trial · Day 11", desc: "Triggers Day 11 value recap modal" },
  { id: "pro_trial_day13", label: "Pro Trial · Day 13", desc: "Triggers crimson pill + 24h modal" },
  { id: "pro_trial_expired", label: "Trial Expired (Day 15)", desc: "Graceful Free downgrade, data kept" },
  { id: "free", label: "Free Tier", desc: "1 Preset, 1 Split, Pro gates locked" },
  { id: "pro_monthly", label: "Pro Monthly", desc: "Active Web/IAP paid subscription" },
  { id: "pro_annual", label: "Pro Annual", desc: "Active annual Pro entitlement" },
];

export function DevBillingSimulator() {
  const { devBillingOpen, setDevBillingOpen, entitlement, simulateBillingState } = useAetheriaStore();
  const isDevSimulatorEnabled = process.env.NEXT_PUBLIC_ENABLE_DEV_BILLING_SIMULATOR !== "false";

  if (!isDevSimulatorEnabled || !devBillingOpen) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-sm border-l border-hairline-strong bg-obsidian-elevated/95 p-5 shadow-2xl backdrop-blur-xl">
      <div className="flex items-center justify-between border-b border-hairline pb-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-signal-protein">
          <Sliders className="h-4 w-4" />
          Dev Billing Simulator
        </div>
        <button
          onClick={() => setDevBillingOpen(false)}
          className="rounded-lg p-1 text-obsidian-muted hover:bg-white/5 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 rounded-xl border border-hairline bg-obsidian-void p-3 text-xs">
        <div className="text-obsidian-muted">Active Entitlement</div>
        <div className="telemetry-num mt-1 text-sm font-semibold text-white">
          {entitlement.tier.toUpperCase()} · {entitlement.is_pro ? "PRO UNLOCKED" : "FREE LOCKED"}
        </div>
        <div className="mt-1 text-[11px] text-obsidian-muted">
          Adapter: <span className="text-white">{entitlement.provider}</span> (disabled in prod)
        </div>
      </div>

      <div className="mt-4 space-y-2">
        {PRESETS.map((p) => (
          <button
            key={p.id}
            onClick={() => simulateBillingState(p.id)}
            className="w-full rounded-xl border border-hairline bg-obsidian-surface/60 px-3.5 py-2.5 text-left transition hover:border-signal-protein/40 hover:bg-obsidian-surface"
          >
            <div className="text-xs font-medium text-white">{p.label}</div>
            <div className="text-[11px] text-obsidian-muted">{p.desc}</div>
          </button>
        ))}
      </div>
    </div>
  );
}
