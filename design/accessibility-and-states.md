# Accessibility, States, and Responsive Rules

Applies to every screen. Where a screen needs something specific it is noted in
`screens.md`.

## Universal states
Every data surface implements all five:
1. **Loading** - shimmer rows/tiles matching final layout (no spinners on
   tables). Keep header + filters interactive.
2. **Empty** - EmptyState: one-line cause + a single primary CTA that starts the
   happy path (e.g. "Register a seed dataset").
3. **Error** - ErrorState: plain-language cause, a retry, and a copyable
   correlation id. Never blame the user; never show a raw stack trace.
4. **Partial / stale** - when polling fails mid-session, show a subtle "stale -
   reconnecting" chip; keep last-good data visible.
5. **Success / realtime** - value transitions animate subtly; new rows arrive
   behind a "N new" pill rather than shifting the operator's current row.

## Accessibility (target: WCAG 2.1 AA)
- **Contrast:** body text >= 4.5:1, large text + UI affordances >= 3:1 on their
  surface. Status never by hue alone - always icon or label too.
- **Keyboard:** full operability. Visible focus ring (`--border-focus`, 2px).
  Logical tab order. cmd-k command palette. Tables: arrow-key cell nav, enter to
  open, space to select. Drawers/modals trap focus and restore it on close.
- **Screen readers:** semantic landmarks (nav/main/aside), table headers
  associated, live regions (`aria-live=polite`) for job progress and run status;
  the kill-switch uses `aria-live=assertive` when state changes.
- **Critical actions:** kill-switch, promote, and any actuating control are
  reachable by keyboard, have confirm dialogs that state the consequence, and
  are not color-only.
- **Motion:** honor `prefers-reduced-motion` - drop transitions, keep state.
- **Density:** a comfortable/dense toggle; respects browser zoom to 200% without
  loss of function.
- **Targets:** interactive hit area >= 32x32px even in dense tables.

## Responsive rules
This is a desktop-first control surface; it must stay usable down to a laptop
and degrade gracefully on tablets. Phones are read-only.
- **>= 1280px (primary):** persistent sidebar (240px), multi-column detail +
  table side-by-side, drawers open beside content.
- **1024-1279px:** sidebar collapses to icons (56px); detail drawers overlay.
- **640-1023px (tablet):** single column; tables become stacked cards for the
  most-important columns; charts simplify to one series + legend.
- **< 640px (phone, read-only):** dashboards and the audit/agent trace are
  viewable; create/promote/killswitch actions are hidden with a "use a larger
  screen for control actions" note (safety: no actuation from a phone).
- The KillSwitchIndicator remains visible at every breakpoint on Brain screens.

## Internationalization & formatting
- Numbers: tabular mono, with units (ms, %, GPU-h). Locale-aware grouping.
- Timestamps: relative ("2m ago") with absolute ISO on hover; a global UTC/local
  toggle. Audit always shows absolute UTC.
- Text externalized for translation; layouts tolerate +35% string length.
