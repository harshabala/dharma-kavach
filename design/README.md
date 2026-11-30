# dharma-kavach design system

Made 2026-11-30 by the coordinator so the owner can refine dharma-kavach's design in OpenPencil and hand the changes to a coding
agent. Everything here except `CHANGES.md` is generated from code; do not edit the JSON by hand.


| File | What it holds |
|---|---|
| `dharma-kavach.fig` | Open in OpenPencil. Pages: **Tokens** (colour and dimension variables, with modes), **Motion**, **States**, **Screens**. |
| `tokens.json` | Every design token in W3C format, each with `source: "file:line"`. |
| `motion.json` | Animation tokens, `@keyframes` with steps, and where reduced motion is honoured. |
| `fig.json` | Which tokens play which role (accent, surface…) and which screenshots go on the States and Screens pages. |
| `CHANGES.md` | The owner's change list for the coding agent. |

## The loop

1. Open `dharma-kavach.fig` in OpenPencil. Change colours and sizes in the Variables panel (collections "dharma-kavach / Colour" and
   "dharma-kavach / Dimension"); the swatches and the States grid follow. Draw proposals over screenshots on the Screens page.
2. Record each change in `CHANGES.md`: the token name, old and new value, and the source line printed under its swatch.
3. Ask the coding agent: "Apply design/CHANGES.md in dharma-kavach." It edits the source lines, regenerates, rebuilds, screenshots.

## Regenerate

    python3 -I design/tools/extract_css_tokens.py . apps/web/src/app/globals.css apps/web/src && python3 -I design/tools/extract_tailwind_tokens.py . apps/web/tailwind.config.ts
    python3 -I design/tools/build_fig.py .

The States grid is drawn from tokens, not captured from the app. Lint: `openpencil lint design/dharma-kavach.fig --preset strict`
(at build time: 90 errors, 273 warnings; the warnings are mostly the reference sheet's own labels).
