import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        forest: {
          50: "#f3f8f6",
          100: "#e6f0eb",
          200: "#cfe2d8",
          300: "#a8c9b7",
          400: "#72a88b",
          500: "#4a8668",
          600: "#356d54",
          700: "#2b5845",
          800: "#23473a",
          900: "#1c3a30",
          950: "#122722",
        },
        emeraldBrand: "#2f6f57",
        emeraldRich: "#3f8a6d",
        mint: "#edf7f2",
        mintSoft: "#f5faf8",
        champagne: "#d7b97a",
        champagneDeep: "#b99245",
        champagneSoft: "#fbf3df",
        warmwhite: "#fbfaf7",
        parchment: "#f5f1e8",
        charcoal: "#2b2b28",
        ink: "#1f2a26",
        slateInk: "#5d6a66",
        navyAccent: "#355c7d",
        coral: "#e07a5f",
        skyTint: "#edf5fb",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "Georgia", "serif"],
      },
      boxShadow: {
        soft: "0 4px 14px rgba(28,58,48,.06), 0 1px 2px rgba(28,58,48,.04)",
        card: "0 10px 30px rgba(28,58,48,.08), 0 2px 6px rgba(28,58,48,.04)",
        gold: "0 8px 24px rgba(185,146,69,.18)",
        inset: "inset 0 1px 0 rgba(255,255,255,.8)",
        glow: "0 0 0 1px rgba(63,138,109,.12), 0 12px 28px rgba(47,111,87,.12)",
      },
      backgroundImage: {
        "emerald-gold": "linear-gradient(135deg,#1c3a30 0%,#2f6f57 55%,#6a8f5f 100%)",
        "warm-fade": "linear-gradient(180deg,#fbfaf7 0%,#f3f7f4 100%)",
        "hero-mesh": "radial-gradient(900px 500px at 10% -10%, rgba(215,185,122,.28), transparent 60%), radial-gradient(700px 420px at 90% 0%, rgba(63,138,109,.22), transparent 55%), linear-gradient(180deg,#fbfaf7 0%,#f2f8f5 100%)",
      },
      borderRadius: {
        "4xl": "1.5rem",
      },
      keyframes: {
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "0% 50%" },
          "100%": { backgroundPosition: "100% 50%" },
        },
      },
      animation: {
        fadeUp: "fadeUp .45s cubic-bezier(.22,1,.36,1) both",
        shimmer: "shimmer 6s ease infinite",
      },
    },
  },
  plugins: [],
};

export default config;
