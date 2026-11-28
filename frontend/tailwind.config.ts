import type { Config } from "tailwindcss";

// "Vigilant Clarity" design tokens (see DESIGN.md in the design export).
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#f4f6f9",
        card: "#ffffff",
        line: "#e2e8f0",
        accent: "#0284c7",
        "accent-dark": "#0369a1",
        teal: "#0891b2",
        safe: "#059669",
        warn: "#d97706",
        high: "#ea580c",
        crit: "#dc2626",
        ink: "#0f172a",
        ink2: "#334155",
      },
      fontFamily: {
        display: ["Space Grotesk", "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0px 2px 8px -2px rgba(15,23,42,0.04), 0px 1px 3px 0px rgba(15,23,42,0.02)",
        float: "0px 10px 25px -5px rgba(15,23,42,0.08), 0px 4px 10px -2px rgba(15,23,42,0.03)",
      },
    },
  },
  plugins: [],
};
export default config;
