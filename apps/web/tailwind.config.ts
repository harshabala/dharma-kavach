import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["IBM Plex Sans", "ui-sans-serif", "system-ui"],
        mono: ["IBM Plex Mono", "ui-monospace", "monospace"],
      },
      colors: {
        ink: "#0c0d0b",
        paper: "#ece7d5",
        rust: "#b4532a",
        moss: "#7d8a4e",
      },
    },
  },
  plugins: [],
};

export default config;
