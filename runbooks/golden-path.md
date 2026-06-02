# Runbook: weld-QC golden path (mock -> rented GPU)

The canonical end-to-end story, runnable on a laptop today and on a rented GPU
later with a single env flip. This is the demo and the acceptance test.

## What it proves
A tiny real seed set becomes a validated, signed, deployed model that an audited
agent uses to make safe physical-QC decisions - and the system improves itself
from runtime misses. It exercises every guarantee: eval-as-gate, supply-chain
signing, RBAC + immutable audit, kill-switch/dry-run, human-in-the-loop, and the
closed-loop feedback seam.

## Run it (mock, no GPU)
```bash
make install
make golden-path
```
Expected tail: `RESULT: PASS - weld-QC golden path complete.` (exit 0).

What you should see:
1. **Curate** - 18 real labeled samples registered as the seed set.
2. **Generate + label + train + gate** - hundreds of synthetic samples, a chunk
   auto-rejected by Cosmos Reason, then an eval report that clears the readiness
   gate (recall >= 0.995, FRR <= 0.02, uplift >= 0, FID <= 50).
3. **Register + promote** - the model is signed with an SBOM and published as a
   NIM ref; promoted to production.
4. **Serve + inspect** - the Brain serves it and inspects three frames:
   - *clear defect* -> flags + halts the line (high confidence),
   - *nominal* -> notifies (QC pass),
   - *ambiguous* -> routes to a human, actuation simulated only.
5. **Feedback** - the ambiguous miss is queued as privacy-safe feedback for the
   Factory (prompt + metadata + embedding; no raw imagery).
6. **Govern** - the audit chain verifies; usage is metered.

## Run it on a rented GPU (real NIMs)
1. Bring up the NIMs and validate one end to end: see
   [`gpu-smoke-test.md`](gpu-smoke-test.md) and `make gpu-smoke`.
2. Set `NORTHSTAR_MODE=real` plus the `NIM_*_ENDPOINT` + `NVIDIA_API_KEY` vars.
3. Run the exact same command:
   ```bash
   NORTHSTAR_MODE=real make golden-path
   ```
   No code changes - the adapters route to the real Cosmos + Nemotron NIMs.

## Where to watch it in the UI
Per the design spec (`design/screens.md`): Factory Jobs -> Datasets -> Eval
Report -> Model Registry, then Brain Agent Trace (the perceive->reason->act
timeline with audit drill-down) and Safety (kill-switch). The whole story is
cross-linked.

## Related runbooks
- Full closed loop incl. drift-triggered retrain: `make demo`
  (`runbooks/closed_loop_demo.py`).
- Safety harness: `make redteam` (`security/redteam.py`).
- Canary/rollback, DR, air-gap update: the other files in this folder.

## Troubleshooting
- **Gate FAIL in mock:** raise `n_samples` (more synthetic -> higher modeled
  recall/uplift); the gate is intentionally strict.
- **No model registered:** the gate blocked it - open the eval report and read
  `gate.reasons`. This is the system working as designed.
- **Real mode hangs:** a NIM is still loading weights or an endpoint is wrong -
  run `make gpu-smoke` first.
