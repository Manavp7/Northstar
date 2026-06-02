# Design Language - "Industrial Precision"

This is the design system for the two operator consoles (Factory + Brain) and
the governance/admin surfaces. It is a **specification**: the team builds the
app separately on the recommended stack. No application code lives in this repo.

## Recommended build stack
React + Vite + TypeScript, Tailwind CSS (mapped to `tokens.json`), shadcn/ui
(Radix primitives), TanStack Query (server state) + TanStack Table (dense grids),
visx or Recharts (charts), Zustand (local UI state), `react-router`. Generate
typed API clients from `docs/api/*.openapi.json`, or use `@abc/northstar-sdk`.

## Principles
1. **High signal, low chrome.** This is a control room, not a marketing site.
   Dense, flat, fast. Every pixel earns its place.
2. **Dark-first.** Operators watch these screens for hours next to camera feeds.
   Deep neutral surfaces, one accent, color reserved for status meaning.
3. **Truth over decoration.** No gradients, no drop shadows on content, no
   skeumorphism. Elevation = a surface step + a 1px border.
4. **Monospace for machine values.** IDs, hashes, metrics, latencies, model
   refs, seeds - always mono so they align and scan.
5. **Status is a language.** success / warn / danger / info map to fixed hues
   and are always paired with a label or icon (never color alone).
6. **Safety is always reachable.** The kill-switch and dry-run state are visible
   from every Brain screen, never more than one click away.
7. **Provenance everywhere.** Synthetic vs real, generator + seed, who/what
   labelled it, and the audit trail are first-class, not buried.

## Color
Neutral surface ramp (`bg.base` -> `surface3`) with a **single** accent
(`#4F8CFF`) for interactive emphasis and selection. Status palette
(success/warn/danger/info) is used sparingly and consistently. Data-viz has its
own fixed roles: real = blue, synthetic = violet, rejected = grey, uplift =
green. See `tokens.json` / `tokens.css`.

Contrast: body text on base/surface meets WCAG AA (>= 4.5:1); large text and
non-text UI meet >= 3:1. Never encode state with hue alone.

## Typography
- Sans: **Inter** for UI text.
- Mono: **JetBrains Mono** for IDs, metrics, code, audit hashes.
- Scale defined in `tokens.json` (display 28 -> caption 12). Tight line-heights
  for density; numerals tabular in tables.

## Spacing, radius, elevation
- 4px spacing base. Tables use 30-36px rows (dense toggle available).
- Radius: 4px default (2px on inputs/badges, 6px on cards/modals).
- Flat. Shadows only on transient layers (popover/modal/toast).

## Motion
- Fast (120ms) for hover/press; base (180ms) for panels/drawers.
- Easing `cubic-bezier(0.2,0,0,1)`.
- Respect `prefers-reduced-motion`: state changes still apply, transitions drop.
- Live data updates animate value changes subtly (no layout thrash); never
  auto-scroll a list the operator is reading.

## Voice
Terse, technical, imperative. "Promote to production", "Engage kill-switch",
"Gate failed: recall 0.987 < 0.995". Numbers carry units. No marketing tone.
