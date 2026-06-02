from brain.service import get_brain_service
from factory.service import FactoryService
from libs.rbac_audit import Principal
from libs.schemas.agent import AgentRequest
from libs.schemas.generation import GenerationRequest
from seam.publisher import SeamPublisher


def test_closed_loop_retrains_on_drift():
    tenant = "tseam"
    factory = FactoryService()
    brain = get_brain_service()

    ds = factory.create_seed_dataset(
        tenant, "seed", [{"uri": f"mem://s/{i}.png", "defect": i % 3 == 0} for i in range(15)]
    )
    factory.run_job(factory.submit_job(GenerationRequest(
        tenant_id=tenant, seed_dataset_id=ds.id, n_samples=150,
        transfer_variations=["lighting", "wear"], seed=2,
    )).id)
    v1 = len(factory.registry.list(tenant))
    assert v1 >= 1

    # generate enough low-confidence misses to trip drift
    for i in range(3):
        brain.invoke(
            AgentRequest(tenant_id=tenant, objective="inspect weld for defects",
                         media_uris=[f"mem://line/ambiguous_defect_{i}.png"]),
            Principal(tenant_id=tenant),
        )

    seam = SeamPublisher(factory=factory, brain=brain)
    summary = seam.run_once(tenant)
    assert summary["ingested_misses"] >= 2
    assert summary["retrained"] is True
    assert len(factory.registry.list(tenant)) > v1
