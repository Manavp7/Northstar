# Runbook: backup & disaster recovery

The appliance is the system of record for a client's data and models. Nothing
leaves the box, so backup/restore is local and must be airtight.

## What to back up (and how often)
| Asset | Store | Frequency | Notes |
|---|---|---|---|
| Postgres (datasets, jobs, metadata) | `pg_dump` -> encrypted volume | hourly + WAL archiving | RPO <= 1h |
| Object store (samples, SBOMs, artifacts) | MinIO bucket mirror (`mc mirror`) | hourly | versioned bucket |
| Model registry (MLflow + NIM images) | registry export + image tars | on each promote | immutable per version |
| Audit chain (`AUDIT_LOG_PATH`) | append-only -> WORM volume | continuous | tamper-evident; verify on restore |
| Helm values / secrets | sealed-secrets + git | on change | excludes plaintext keys |

## Backup
```bash
pg_dump "$DATABASE_URL" | gzip > backup/pg-$(date +%F-%H).sql.gz
mc mirror --overwrite local/northstar backup/objects/
cp "$AUDIT_LOG_PATH" backup/audit-$(date +%F-%H).log
```

## Restore (RTO target: < 2h)
1. Stand up infra (Postgres+pgvector, MinIO, Redis, MLflow) via Helm/compose.
2. Restore Postgres: `gunzip -c backup/pg-*.sql.gz | psql "$DATABASE_URL"`.
3. Restore objects: `mc mirror backup/objects/ local/northstar`.
4. Restore audit log to `AUDIT_LOG_PATH`, then **verify chain integrity**:
   ```bash
   python -c "from libs.rbac_audit import get_audit_chain as g; print('valid:', g().verify())"
   ```
   A `False` here means tampering/corruption - do not resume actuation; escalate.
5. Reload NIM images into the registry (air-gap install step) and `helm upgrade`.
6. Run `make gpu-smoke` then `make golden-path` to confirm the full path.

## Targets
- **RPO**: <= 1 hour (hourly snapshots + WAL).
- **RTO**: <= 2 hours (infra + restore + smoke).

## Drills
Run a restore drill quarterly on a spare node; record the measured RTO and the
audit `verify()` result in the compliance log.
