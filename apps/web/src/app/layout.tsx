import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { ShellHeader } from "@/components/ShellHeader";
import { CommandBarModal } from "@/components/ai/CommandBarModal";
import { DevBillingSimulator } from "@/components/billing/DevBillingSimulator";
import { TrialMilestoneModal } from "@/components/billing/TrialTelemetryPill";

const sans = Inter({ subsets: ["latin"], variable: "--font-geist-sans" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-geist-mono" });

export const metadata: Metadata = {
  title: "Aetheria OS — Obsidian Bio-Fuel & Training Terminal",
  description: "AI-Native, Cross-Platform Nutrition, Training & Cognitive Bio-Fuel SaaS.",
  manifest: "/manifest.json",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${sans.variable} ${mono.variable}`}>
      <body className="min-h-screen bg-obsidian-void font-sans text-white antialiased">
        <ShellHeader />
        <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
        <CommandBarModal />
        <TrialMilestoneModal />
        <DevBillingSimulator />
      </body>
    </html>
  );
}
