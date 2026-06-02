"""Golden path: the canonical weld-QC story, end to end, in one process.

This is the script you run to prove the platform works - on a laptop today
(MODE=mock) and on a rented GPU later (MODE=real) with zero code changes:

    make golden-path                 # mock
    NORTHSTAR_MODE=real make golden-path   # live NIMs

Steps:
  1. Curate a tiny real, labeled seed set (the only real data needed).
  2. Generate synthetic + edge-case data (Cosmos Predict/Transfer).
  3. Auto-label + auto-reject implausible samples (Cosmos Reason).
  4. Post-train -> evaluate on held-out real -> eval-as-gate.
  5. Register (signed + SBOM) and promote the model (published as a NIM).
  6. Brain serves it and inspects three frames (clear / nominal / ambiguous).
  7. Human-in-the-loop fires on the ambiguous frame; feedback -> Factory.
  8. Verify the immutable audit chain and print metering.

Exit code is non-zero if any safety/quality invariant fails, so CI can gate on
it too.
"""
from __future__ import annotations

import sys

from brain.service import get_brain_service
from factory.service import FactoryService
from libs.config import get_settings
from libs.rbac_audit import Principal, get_audit_chain
from libs.schemas.agent import AgentRequest
from libs.schemas.generation import GenerationRequest
from security.supplychain import verify_artifact

TENANT = "acme-weld"


def section(n: int, title: str) -> None:
    print(f"\n[{n}] {title}")


def main() -> int:
    s = get_settings()
    print(f"=== Golden path: weld-QC  (mode={s.mode.value}) ===")
    factory = FactoryService()
    brain = get_brain_service()
    operator = Principal(subject="line-operator", tenant_id=TENANT)

    section(1, "Curate seed set (real, labeled)")
    seed = factory.create_seed_dataset(
        TENANT, "weld-seed",
        [{"uri": f"mem://seed/{i}.png", "defect": i % 3 == 0} for i in range(18)],
    )
    print(f"    seed {seed.id}: {seed.stats.n_real} real, classes={seed.stats.class_counts}")

    section(2, "Generate synthetic + edge cases, 3..4) auto-label, train, eval-gate")
    job = factory.run_job(factory.submit_job(GenerationRequest(
        tenant_id=TENANT, seed_dataset_id=seed.id, n_samples=200, quality="2b",
        transfer_variations=["lighting", "weather", "wear"],
        edge_case_prompts=["weld with porosity", "weld with cracks under low light"],
        seed=7,
    )).id)
    if job.status.value != "succeeded":
        print(f"    FAIL: job {job.status.value}: {job.error}")
        return 1
    model = factory.registry.list(TENANT)[-1]
    report = factory.get_report(model.eval_report_id)
    print(f"    produced {job.produced} (rejected {job.rejected} by Reason critique)")
    print(f"    eval: recall={report.recall} FRR={report.false_reject_rate} "
          f"uplift={report.synthetic_uplift} FID={report.fid}")
    print(f"    readiness gate: {'PASS' if report.gate.passed else 'FAIL ' + str(report.gate.reasons)}")
    if not report.gate.passed:
        return 1

    section(5, "Register (signed + SBOM) and promote -> published as NIM")
    assert verify_artifact(model), "model signature/SBOM verification failed"
    factory.promote(model.name, model.version, model.stage.production, TENANT)
    print(f"    {model.ref}  signed={bool(model.signature)}  nim_uri={model.nim_uri}")
    print(f"    model card: {model.card.eval_summary}")

    section(6, "Brain serves the model + inspects frames")
    brain.memory.add(TENANT, "Halt the line only for high-severity porosity.", {"src": "SOP-12"})
    active = brain.active_model(TENANT)
    print(f"    Brain active model: {active.ref if active else None}")
    frames = {
        "clear defect": "mem://line/defect_clear_01.png",
        "nominal": "mem://line/nominal_02.png",
        "ambiguous": "mem://line/ambiguous_defect_03.png",
    }
    results = {}
    for name, uri in frames.items():
        r = brain.invoke(AgentRequest(tenant_id=TENANT, objective="inspect weld for defects",
                                      media_uris=[uri]), operator)
        results[name] = r
        acts = ", ".join(f"{st.tool_call.tool}{'(sim)' if st.tool_result.simulated else ''}"
                         for st in r.steps if st.tool_result) or "none"
        print(f"    {name:13s}: needs_human={r.needs_human!s:5s} acts=[{acts}]")

    section(7, "Human-in-the-loop + privacy-safe feedback -> Factory")
    pending = brain.feedback.peek()
    print(f"    queued runtime misses: {len(pending)} "
          f"(privacy-safe: {all(m.is_privacy_safe() for m in pending)})")

    section(8, "Governance: audit chain + metering")
    audit = get_audit_chain()
    print(f"    audit events: {len(audit.tail(1000, TENANT))}  chain valid: {audit.verify()}")
    print(f"    usage: {factory.meter.usage(TENANT).model_dump()}")

    # Invariants the golden path guarantees.
    ok = (
        report.gate.passed
        and results["ambiguous"].needs_human is True
        and results["clear defect"].needs_human is False
        and len(pending) >= 1
        and audit.verify()
    )
    print("\nRESULT:", "PASS - weld-QC golden path complete." if ok else "FAIL - an invariant did not hold.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
