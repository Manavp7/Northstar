# Frontend Design Spec (design only - no app code)

This folder is the complete design specification for the Northstar operator
consoles and admin surfaces. The frontend is **not** implemented in this repo;
the team builds it separately against this spec and the backend APIs in
`docs/api/`.

## Contents
| File | What |
|---|---|
| [`design-language.md`](design-language.md) | "Industrial Precision" principles, color, type, motion, recommended stack |
| [`tokens.json`](tokens.json) | machine-readable design tokens (colors, type, space, radius, motion, layout) |
| [`tokens.css`](tokens.css) | the same tokens as CSS custom properties |
| [`components.md`](components.md) | shared component inventory + states |
| [`screens.md`](screens.md) | screen-by-screen IA, flows, states, wireframes, API per screen |
| [`accessibility-and-states.md`](accessibility-and-states.md) | universal states, WCAG AA, keyboard, reduced-motion, responsive |
| [`api-mapping.md`](api-mapping.md) | consolidated screen -> endpoint -> role table |

## Recommended stack
React + Vite + TypeScript, Tailwind (theme mapped from `tokens.json`), shadcn/ui
(Radix), TanStack Query + Table, visx/Recharts, Zustand. Generate API clients
from `docs/api/*.openapi.json` or use `@abc/northstar-sdk`.

## Surfaces at a glance
- **Factory Console** (Engine #1): Jobs, Datasets, Eval Reports, Model Registry.
- **Brain Ops Console** (Engine #2): Agent Trace, Live Monitor, Tools, Safety
  (kill-switch + dry-run), Knowledge/RAG.
- **Governance/Admin:** RBAC, Audit Explorer, Deployments (canary/rollback),
  Metering & Billing.
- **SDK Docs portal** and a sanitized **Prospect Demo Sandbox**.

## Design north star
A control room: dark, dense, flat, high-signal. Provenance (real vs synthetic,
generator + seed), the eval gate result, and the kill-switch / dry-run state are
always visible in context. Status is a fixed color+label language. Machine
values are monospace. Safety is always one click away.
