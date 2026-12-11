import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{ts,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        obsidian: {
          void: "#060608",
          elevated: "#0E0F12",
          surface: "#14161B",
          muted: "#717684",
          ghost: "#3A3E4A",
        },
        signal: {
          protein: "#E2F1FF",
          carbs: "#F5A623",
          fats: "#A78BFA",
          optimal: "#10B981",
          critical: "#EF4444",
        },
      },
      fontFamily: {
        sans: ["var(--font-geist-sans)", "Inter", "system-ui", "sans-serif"],
        mono: ["var(--font-geist-mono)", "JetBrains Mono", "monospace"],
      },
      borderColor: {
        hairline: "rgba(255, 255, 255, 0.07)",
        "hairline-strong": "rgba(255, 255, 255, 0.14)",
      },
      boxShadow: {
        "glow-protein": "0 0 18px -4px rgba(226, 241, 255, 0.28)",
        "glow-carbs": "0 0 18px -4px rgba(245, 166, 35, 0.25)",
        "glow-fats": "0 0 18px -4px rgba(167, 139, 250, 0.25)",
        "glow-optimal": "0 0 18px -4px rgba(16, 185, 129, 0.28)",
        "glow-critical": "0 0 18px -4px rgba(239, 68, 68, 0.30)",
      },
      keyframes: {
        "liquid-wave": {
          "0%, 100%": { transform: "translateX(0%)" },
          "50%": { transform: "translateX(-25%)" },
        },
        "telemetry-pulse": {
          "0%, 100%": { opacity: "0.85" },
          "50%": { opacity: "0.45" },
        },
      },
      animation: {
        "liquid-wave": "liquid-wave 6s ease-in-out infinite",
        "telemetry-pulse": "telemetry-pulse 2.4s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

export default config;
