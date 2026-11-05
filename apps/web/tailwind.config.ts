import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["IBM Plex Sans", "ui-sans-serif", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
      },
      colors: {
        ink: "#0b0c09",
        canvas: "#12130f",
        surface: "#181a15",
        "surface-elevated": "#20221c",
        paper: "#e8e6dc",
        muted: "#8a8674",
        subtle: "#5a5749",
        rust: "#b8543f",
        ochre: "#c28b38",
        sage: "#6d8c6d",
        steel: "#5b7b8c",
        border: {
          subtle: "#262922",
          strong: "#3a3d33",
        },
      },
    },
  },
  plugins: [],
};

export default config;
