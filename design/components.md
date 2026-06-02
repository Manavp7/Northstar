# Component Inventory

Shared, reusable components across all surfaces. Built on shadcn/ui (Radix) +
Tailwind mapped to `tokens.json`. Each lists purpose, key props, and states.

## Layout
- **AppShell** - left `SidebarNav` (collapsible, 240/56px), top `CommandBar`,
  scrollable content (max 1440px). Slots: header actions, breadcrumb.
- **SidebarNav** - grouped items (Factory / Brain / Governance), active state =
  accent left-border + `accent.subtleBg`. Tenant switcher pinned at top.
- **CommandBar** - global search (cmd-k), tenant context, mode badge
  (`mock`/`real`), environment chip, user menu. On Brain screens also shows the
  **KillSwitchIndicator**.
- **PageHeader** - title (h1), description, primary action(s), filter row.

## Data display
- **DataTable** (TanStack Table) - dense rows, sticky header, column sort,
  multi-filter, row selection, column visibility, pagination/virtualized.
  Mono cells for IDs/metrics. States: loading (shimmer rows), empty, error.
- **StatTile** - label + big mono value + delta (up/down, colored by good/bad
  direction) + sparkline slot.
- **StatusBadge** - {success|warn|danger|info|neutral} + label + optional icon.
  Used for job status, gate pass/fail, model stage, killswitch.
- **KeyValueList** - left-aligned labels, mono values; used in detail drawers.
- **ProvenanceTag** - small chip: source (real/synthetic) + generator + seed.
- **DiffView** - side-by-side dataset/version diff (added/removed/changed counts,
  class-balance bars).
- **CodeBlock** - mono, copyable, for SDK snippets and JSON payloads.

## Charts (visx/Recharts)
- **BarCompare** - real vs synthetic vs augmented (accuracy/uplift).
- **GaugeThreshold** - a metric vs its gate threshold (pass green / fail red),
  used on Eval Reports (recall, FRR, FID, uplift).
- **TimeSeries** - latency / throughput / confidence over time.
- **DonutBalance** - class balance + rejected share.

## Agent / runtime
- **AgentTraceTimeline** - vertical stepper: perceive -> reason -> plan -> tool
  -> act. Each node: kind icon, model badge, latency (mono), confidence meter,
  expandable detail. Tool nodes show args (schema-validated), result, and
  `simulated`/`blocked` flags.
- **StepDetailDrawer** - full payload for a step + its linked audit event(s).
- **ConfidenceMeter** - 0-1 bar; below human-floor tinted warn.
- **ToolCard** - tool name, description, actuating flag, JSON schema viewer,
  enable/disable toggle (operator).
- **KillSwitchControl** - large two-state control (Armed / ENGAGED), requires
  confirm to engage, instant; always reachable. Distinct danger styling.
- **DryRunToggle** - global per-run switch; when on, a persistent banner states
  "Dry-run: no physical actions will execute".

## Governance
- **AuditExplorer** - virtualized append-only log; columns seq, time, actor,
  action, resource, hash (mono, truncated, copy). Chain-integrity banner
  (valid/broken) from `verify()`. Filter by tenant/action/time.
- **RBACMatrix** - roles x permissions grid (read-only view of the policy).
- **CanaryControl** - stable vs canary weight slider, health deltas, Promote /
  Roll back buttons with confirm.
- **UsageMeter** - GPU-hours / agent-runs / seats / samples per tenant, period
  selector, export.

## Feedback & states
- **EmptyState** - icon, one-line cause, primary CTA (e.g. "Create seed dataset").
- **ErrorState** - cause + retry + correlation id; never blames the user.
- **Toast** - transient success/error; errors persist until dismissed.
- **ConfirmDialog** - destructive/promote/killswitch actions; types the
  consequence ("This halts production line 3").
- **InlineValidation** - JSON-schema-driven field errors mirroring backend
  tool/param schemas.
