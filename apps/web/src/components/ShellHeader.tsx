"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Command, CreditCard, Database, Dumbbell, Flame, Timer } from "lucide-react";
import { useAetheriaStore } from "@/store/useAetheriaStore";
import { TrialTelemetryPill } from "@/components/billing/TrialTelemetryPill";

const NAV_LINKS = [
  { href: "/", label: "Fuel HUD", icon: Flame },
  { href: "/training", label: "Training", icon: Dumbbell },
  { href: "/micros", label: "Micros & Stack", icon: Activity },
  { href: "/billing", label: "Plans", icon: CreditCard },
];

export function ShellHeader() {
  const pathname = usePathname();
  const { setCommandBarOpen, loadDemoWorkspace, restTimerActive, restTimerSec, tickRestTimer } =
    useAetheriaStore();

  useEffect(() => {
    if (!restTimerActive) return;
    const id = setInterval(tickRestTimer, 1000);
    return () => clearInterval(id);
  }, [restTimerActive, tickRestTimer]);

  const formatTimer = (sec: number) =>
    `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;

  return (
    <header className="sticky top-0 z-40 border-b border-hairline bg-obsidian-void/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-signal-protein shadow-glow-protein" />
            <span className="text-sm font-semibold tracking-[0.18em] text-white">AETHERIA OS</span>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            {NAV_LINKS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? "bg-white/10 text-white"
                      : "text-obsidian-muted hover:bg-white/[0.04] hover:text-white"
                  }`}
                >
                  <item.icon className="h-3.5 w-3.5" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2">
          {restTimerActive && (
            <div className="flex items-center gap-1.5 rounded-full border border-signal-carbs/40 bg-signal-carbs/10 px-2.5 py-1 text-[11px] text-signal-carbs">
              <Timer className="h-3.5 w-3.5" />
              <span className="telemetry-num">{formatTimer(restTimerSec)}</span>
            </div>
          )}

          <button
            onClick={() => setCommandBarOpen(true)}
            className="flex items-center gap-1.5 rounded-lg border border-hairline bg-obsidian-elevated px-2.5 py-1.5 text-xs text-obsidian-muted transition hover:border-hairline-strong hover:text-white"
          >
            <Command className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">AI Log</span>
            <kbd className="telemetry-num rounded bg-white/5 px-1 text-[10px]">⌘K</kbd>
          </button>

          <button
            onClick={loadDemoWorkspace}
            title="Load 14-Day Demo Workspace"
            className="hidden items-center gap-1.5 rounded-lg border border-hairline px-2.5 py-1.5 text-xs text-obsidian-muted hover:text-white lg:flex"
          >
            <Database className="h-3.5 w-3.5" />
            <span>14D Demo</span>
          </button>

          <TrialTelemetryPill />
        </div>
      </div>

      {/* Responsive mobile route bar (<768px) */}
      <nav
        aria-label="Mobile navigation"
        className="flex items-center justify-around border-t border-hairline px-2 py-1.5 md:hidden"
      >
        {NAV_LINKS.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                active
                  ? "bg-white/10 text-white"
                  : "text-obsidian-muted hover:text-white"
              }`}
            >
              <item.icon className="h-3.5 w-3.5" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
