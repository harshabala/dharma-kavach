import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["CursorGothic", "Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "IBM Plex Mono", "ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
      },
      colors: {
        canvas: "#f7f7f4",
        "canvas-soft": "#fafaf7",
        "surface-card": "#ffffff",
        "surface-strong": "#e6e5e0",
        hairline: "#e6e5e0",
        "hairline-soft": "#efeee8",
        "hairline-strong": "#cfcdc4",
        ink: "#26251e",
        body: "#5a5852",
        muted: "#807d72",
        "muted-soft": "#a09c92",
        primary: "#f54e00",
        "primary-active": "#d04200",
        "timeline-thinking": "#dfa88f",
        "timeline-grep": "#9fc9a2",
        "timeline-read": "#9fbbe0",
        "timeline-edit": "#c0a8dd",
        "timeline-done": "#c08532",
        "semantic-error": "#cf2d56",
        "semantic-success": "#1f8a65",
      },
      borderRadius: {
        xs: "4px",
        sm: "6px",
        md: "8px",
        lg: "12px",
        xl: "16px",
        pill: "9999px",
      },
    },
  },
  plugins: [],
};

export default config;
