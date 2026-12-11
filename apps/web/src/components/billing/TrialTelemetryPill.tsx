"use client";

import React from "react";
import { Lock, Sparkles, X, ShieldCheck } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";

export function TrialTelemetryPill() {
  const { entitlement, setDevBillingOpen } = useAetheriaStore();

  if (entitlement.tier === "pro") {
    return (
      <button
        onClick={() => setDevBillingOpen(true)}
        className="flex items-center gap-1.5 rounded-full border border-signal-optimal/30 bg-signal-optimal/10 px-3 py-1 text-[11px] font-medium tracking-wider text-signal-optimal shadow-glow-optimal"
      >
        <ShieldCheck className="h-3.5 w-3.5" />
        <span className="telemetry-num">PRO ACTIVE</span>
      </button>
    );
  }

  if (entitlement.is_trial) {
    const urgent = entitlement.trial_days_remaining <= 3;
    return (
      <button
        onClick={() => setDevBillingOpen(true)}
        className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-medium tracking-wider transition ${
          urgent
            ? "border-signal-critical/40 bg-signal-critical/15 text-signal-critical shadow-glow-critical"
            : "border-signal-protein/25 bg-white/[0.04] text-signal-protein"
        }`}
      >
        <span className="h-1.5 w-1.5 animate-telemetry-pulse rounded-full bg-current" />
        <span className="telemetry-num">
          PRO TRIAL · {entitlement.trial_days_remaining}D LEFT
        </span>
      </button>
    );
  }

  return (
    <button
      onClick={() => setDevBillingOpen(true)}
      className="flex items-center gap-1.5 rounded-full border border-hairline-strong bg-obsidian-surface px-3 py-1 text-[11px] font-medium tracking-wider text-obsidian-muted hover:text-white"
    >
      <Lock className="h-3 w-3" />
      <span className="telemetry-num">FREE TIER · UPGRADE</span>
    </button>
  );
}

export function TrialMilestoneModal() {
  const { entitlement, milestoneModalDismissed, dismissMilestoneModal, simulateBillingState } =
    useAetheriaStore();

  if (!entitlement.milestone_modal || milestoneModalDismissed) return null;
  const isDay13 = entitlement.milestone_modal === "day_13";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-md">
      <div className="obsidian-panel relative w-full max-w-md rounded-2xl p-6">
        <button
          onClick={dismissMilestoneModal}
          className="absolute right-4 top-4 rounded-lg p-1 text-obsidian-muted hover:bg-white/5 hover:text-white"
          aria-label="Close modal"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-signal-carbs/30 bg-signal-carbs/10 px-2.5 py-1 text-[11px] uppercase tracking-wider text-signal-carbs">
          <Sparkles className="h-3.5 w-3.5" />
          {isDay13 ? "Final 24h of Reverse Trial" : "Day 11 Telemetry Recap"}
        </div>

        <h3 className="text-lg font-semibold text-white">Your 14-Day Bio-Fuel Output</h3>
        <p className="mt-2 text-sm text-obsidian-muted">
          You logged <span className="telemetry-num text-white">42</span> AI meals, tracked{" "}
          <span className="telemetry-num text-white">18,400 kg</span> lifted, and uncovered{" "}
          <span className="telemetry-num text-white">3</span> cognitive clarity patterns.
        </p>

        <div className="mt-4 rounded-xl border border-hairline bg-obsidian-void/70 p-3 text-xs text-obsidian-muted">
          If you drop to Free on Day 15, <span className="text-white">zero historical data is deleted</span>—past
          Pro logs stay read-only while AI Vision, 12-Micro Radar, Pose Tracking, and Cloud Sync lock.
        </div>

        <div className="mt-5 flex gap-2.5">
          <button
            onClick={() => simulateBillingState("pro_annual")}
            className="flex-1 rounded-xl bg-signal-protein px-4 py-2.5 text-xs font-semibold text-obsidian-void transition hover:opacity-90"
          >
            Keep Pro Active
          </button>
          <button
            onClick={dismissMilestoneModal}
            className="rounded-xl border border-hairline px-4 py-2.5 text-xs text-obsidian-muted hover:text-white"
          >
            Later
          </button>
        </div>
      </div>
    </div>
  );
}

export function ProGate({
  featureTitle,
  children,
}: {
  featureTitle: string;
  children: React.ReactNode;
}) {
  const { entitlement, simulateBillingState } = useAetheriaStore();
  if (entitlement.is_pro) return <>{children}</>;

  return (
    <div className="relative overflow-hidden rounded-2xl border border-hairline">
      <div
        aria-hidden="true"
        ref={(el) => {
          if (el) el.setAttribute("inert", "");
        }}
        className="pointer-events-none select-none opacity-25 blur-[3px]"
      >
        {children}
      </div>
      <div className="obsidian-glass-lock absolute inset-0 flex flex-col items-center justify-center p-6 text-center">
        <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-full border border-hairline-strong bg-obsidian-elevated text-signal-protein">
          <Lock className="h-4 w-4" />
        </div>
        <h4 className="text-sm font-semibold text-white">{featureTitle}</h4>
        <p className="mt-1 max-w-xs text-xs text-obsidian-muted">
          Locked on Free Tier. Historical logs remain readable—unlock Pro to reactivate live telemetry.
        </p>
        <button
          onClick={() => simulateBillingState("pro_monthly")}
          className="mt-4 rounded-lg bg-signal-protein px-4 py-2 text-xs font-semibold text-obsidian-void hover:opacity-90"
        >
          Unlock Pro
        </button>
      </div>
    </div>
  );
}
