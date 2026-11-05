---
name: Dharma Kavach Visual System
description: Forensic intelligence desk with archival warm dark-mode tones and high-density typography
colors:
  ink: "#0c0d0b"
  paper: "#ece7d5"
  paper-muted: "#a8a28e"
  rust: "#b4532a"
  rust-hover: "#c85f32"
  moss: "#7d8a4e"
  surface-card: "#151713"
  surface-border: "#262922"
  surface-highlight: "#1e211a"
  status-error: "#cf4d44"
  status-warning: "#d97706"
  status-info: "#3b82f6"
typography:
  display:
    fontFamily: "IBM Plex Sans, system-ui, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  heading:
    fontFamily: "IBM Plex Sans, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 500
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body:
    fontFamily: "IBM Plex Sans, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0em"
  mono:
    fontFamily: "IBM Plex Mono, monospace"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.4
    letterSpacing: "0em"
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
components:
  button-primary:
    backgroundColor: "{colors.rust}"
    textColor: "{colors.paper}"
    rounded: "{rounded.sm}"
    padding: "8px 16px"
  button-primary-hover:
    backgroundColor: "{colors.rust-hover}"
  card-panel:
    backgroundColor: "{colors.surface-card}"
    rounded: "{rounded.md}"
    padding: "16px"
---

## Overview

Dharma Kavach uses an archival, high-density forensic visual language designed for prolonged investigative analysis under low ambient light. It rejects synthetic gradients and generic corporate dashboard templates in favor of a tactile, document-oriented interface that honors real evidence.

## Colors

- **Ink (`#0c0d0b`):** The foundational background. A deep charcoal-obsidian that reduces eye strain while maintaining true black contrast.
- **Paper (`#ece7d5`):** The primary text and foreground color. Warm archival parchment tone that softens harsh high-contrast glare.
- **Paper Muted (`#a8a28e`):** Secondary metadata, labels, timestamps, and secondary table columns.
- **Rust (`#b4532a`):** Primary interactive accent and call to action. Used for primary buttons, active tabs, and highlighted search keywords.
- **Moss (`#7d8a4e`):** Confirmed status, verified evidence tags, and reconciled financial flows.
- **Surface Card (`#151713`):** Dark elevation container background for panels, inspectors, and tabular rows.
- **Surface Border (`#262922`):** Subtle structural dividing lines (1px) preserving spatial grid discipline without visual noise.

## Typography

- **Interface Font (`IBM Plex Sans`):** Neutral, highly legible humanist grotesque. Used for all primary navigation, entity titles, and investigative summaries.
- **Data Font (`IBM Plex Mono`):** Dedicated to technical forensic evidence: PAN numbers, CIN corporate codes, currency values (INR), timestamps, SHA-256 hashes, and character span offsets.

## Layout

- **High-Density Split Architecture:** Tabbed multi-inspector workspace with a persistent header providing investigation title, target entity tags, and status badges.
- **Grid Discipline:** Consistent 8px spacing rhythm (`p-4`, `gap-4`, `p-6`). Never nest cards within cards. Section separation achieved through clean `border-b border-[#262922]` lines.

## Elevation & Depth

- Zero artificial drop-shadow halos. Elevation is represented through tonal shifts (`#0c0d0b` background $\rightarrow$ `#151713` card panel $\rightarrow$ `#1e211a` hover state) with 1px border containment (`#262922`).

## Shapes

- Restrained corner radius (`rounded` 4px to 6px). Retains a crisp, archival, structured dossier feel rather than rounded consumer app bubbly shapes.

## Components

- **Evidence Spans:** Quoted text rendered with a 2px solid `#b4532a` left border, indented with italicized body copy and monospace source badges.
- **Entity Badges:** Schema chips (`[Person]`, `[Company]`, `[Property]`) with monospace uppercase labels and muted background tints.
- **Tabs:** Clean underline/pill indicators with active `#b4532a` highlight and instantaneous state transitions.
- **Zero States:** Clear, actionable empty states with plain-English instructions and SVG upload icons.

## Do's and Don'ts

### Do
- Always display evidence provenance with direct quotes and source identifiers.
- Use monospace for identifiers, amounts, dates, and offsets.
- Provide clear loading indicators and inline error messages with actionable remedies.

### Don't
- Do not use gradient text or floating glassmorphic blurs.
- Do not use emoji as icons; use crisp, single-weight SVGs.
- Do not use kicker/eyebrow labels above headings.
- Never display an extracted claim without offering a direct path to its supporting evidence quote.
