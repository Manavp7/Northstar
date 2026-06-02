"""Closed-loop demo: the whole platform in one process.

  Factory: seed -> generate -> eval-gate -> register (model published as NIM)
  Brain:   serves that model -> runs agents -> emits privacy-safe misses
  Seam:    ingests misses -> drift fires -> targeted retrain -> new model

Run: `make demo`  (mock by default; set NORTHSTAR_MODE=real for live NIMs).
"""
from __future__ import annotations

from brain.service import get_brain_service
from factory.service import FactoryService
from libs.config import get_settings
from libs.rbac_audit import Principal, get_audit_chain
from libs.schemas.agent import AgentRequest
from libs.schemas.generation import GenerationRequest
from seam.publisher import SeamPublisher

TENANT = "acme-weld"


def hr(title: str) -> None:
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


def main() -> int:
    print(f"Closed-loop demo (mode={get_settings().mode.value})")
    factory = FactoryService()
    brain = get_brain_service()

    hr("1) FACTORY: seed -> generate -> eval-gate -> register")
    seed = factory.create_seed_dataset(
        TENANT, "weld-seed",
        [{"uri": f"mem://seed/{i}.png", "defect": i % 3 == 0} for i in range(15)],
    )
    print(f"  seed dataset {seed.id}: {seed.stats.n_real} real samples")
    job = factory.run_job(factory.submit_job(GenerationRequest(
        tenant_id=TENANT, seed_dataset_id=seed.id, n_samples=200,
        transfer_variations=["lighting", "wear"], seed=1,
    )).id)
    model = factory.registry.list(TENANT)[-1]
    report = factory.get_report(model.eval_report_id)
    print(f"  generated {job.produced} synthetic ({job.rejected} auto-rejected by Reason)")
    print(f"  eval gate: recall={report.recall} frr={report.false_reject_rate} "
          f"uplift={report.synthetic_uplift} fid={report.fid} -> PASS={report.gate.passed}")
    print(f"  registered + promoting to production: {model.ref} ({model.nim_uri})")
    factory.promote(model.name, model.version, model.stage.production, TENANT)

    hr("2) BRAIN: serve the model + run agents (some ambiguous)")
    brain.memory.add(TENANT, "Halt the line only for high-severity porosity.", {"src": "SOP-12"})
    active = brain.active_model(TENANT)
    print(f"  Brain active model: {active.ref if active else None}")
    frames = [
        "mem://line/defect_clear_01.png",
        "mem://line/nominal_02.png",
        "mem://line/ambiguous_defect_03.png",
        "mem://line/ambiguous_defect_04.png",
    ]
    for f in frames:
        res = brain.invoke(AgentRequest(tenant_id=TENANT, objective="inspect weld for defects",
                                        media_uris=[f]), Principal(tenant_id=TENANT))
        acts = ", ".join(f"{s.tool_call.tool}{'(sim)' if s.tool_result.simulated else ''}"
                         for s in res.steps if s.tool_result) or "none"
        print(f"  {f.split('/')[-1]:30s} needs_human={res.needs_human!s:5s} acts=[{acts}]")

    hr("3) SEAM: ingest misses -> drift -> targeted retrain")
    seam = SeamPublisher(factory=factory, brain=brain)
    summary = seam.run_once(TENANT)
    print(f"  ingested misses: {summary['ingested_misses']}")
    print(f"  retrained:       {summary['retrained']}  (job {summary['new_job']})")
    models = factory.registry.list(TENANT)
    print(f"  model versions now: {[m.ref for m in models]}")
    factory.promote(models[-1].name, models[-1].version, models[-1].stage.production, TENANT)
    print(f"  Brain now serves:  {brain.active_model(TENANT).ref}")

    hr("4) GOVERNANCE: audit chain integrity")
    audit = get_audit_chain()
    print(f"  audit events: {len(audit.tail(1000, TENANT))}  chain valid: {audit.verify()}")
    print(f"  usage: {factory.meter.usage(TENANT).model_dump()}")

    ok = report.gate.passed and len(models) >= 2 and audit.verify()
    print("\nRESULT:", "PASS - closed loop completed and improved the model." if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
