# Runbook: canary deploy + rollback

The Brain ships behind a stable/canary split so a new model or image version is
proven on a slice of real traffic before full promotion. Eval-as-gate guarantees
the candidate already cleared the readiness thresholds offline; the canary
validates it online.

## Canary a new Brain image / model
```bash
helm upgrade northstar platform/helm/northstar \
  --reuse-values \
  --set brain.canary.enabled=true \
  --set brain.canary.tag=0.1.1 \
  --set brain.canary.weight=10        # 10% of traffic
```
Watch the canary in Grafana (`Northstar Physical-AI Platform` dashboard):
- agent run outcome mix (no rise in `fail` / `needs_human`),
- inference latency p95 within SLO,
- tool-call block rate flat.

## Promote
```bash
helm upgrade northstar platform/helm/northstar --reuse-values \
  --set brain.tag=0.1.1 \
  --set brain.canary.enabled=false
kubectl -n northstar rollout status deploy/brain
```

## Roll back (fast)
```bash
# instant: drop canary traffic to zero
helm upgrade northstar platform/helm/northstar --reuse-values \
  --set brain.canary.weight=0
# or revert the whole release to the previous revision
helm rollback northstar
kubectl -n northstar rollout undo deploy/brain
```

## Model rollback (no redeploy)
Models are versioned in the registry; demote the bad one and re-promote the
prior production version:
```bash
curl -XPOST :8001/models/weld-qc-detector/promote \
  -H 'X-Roles: ml_engineer' \
  -d '{"tenant_id":"acme-weld","version":1,"stage":"production"}'
```
The Brain resolves the active model from the registry, so it picks up the change
on the next run - no restart needed.

## Abort criteria (auto-rollback signals)
- `needs_human` rate > 2x stable baseline for 10 min
- any unexpected actuation block spike
- inference p95 > SLO for 5 min
