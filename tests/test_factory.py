import pytest

from factory.service import FactoryService
from libs.schemas.generation import GenerationRequest, JobStatus


def _run(tenant="tf"):
    svc = FactoryService()
    ds = svc.create_seed_dataset(
        tenant, "seed", [{"uri": f"mem://s/{i}.png", "defect": i % 3 == 0} for i in range(12)]
    )
    job = svc.run_job(svc.submit_job(GenerationRequest(
        tenant_id=tenant, seed_dataset_id=ds.id, n_samples=120,
        transfer_variations=["lighting", "wear"], seed=5,
    )).id)
    return svc, ds, job


def test_factory_pipeline_registers_signed_model():
    svc, ds, job = _run("tf1")
    assert job.status == JobStatus.succeeded
    assert job.produced > 0
    model = svc.registry.list("tf1")[-1]
    assert model.card.readiness_passed
    assert model.signature and model.sbom_uri  # supply-chain attached
    from security.supplychain import verify_artifact

    assert verify_artifact(model) is True


def test_provenance_and_tenant_isolation():
    svc, ds, job = _run("tf2")
    aug = svc.store.get_dataset("tf2", job.output_dataset_id)
    syn = svc.store.get_samples(aug.sample_ids)
    assert any(s.provenance and s.provenance.source == "synthetic" for s in syn)
    # cross-tenant read must fail
    with pytest.raises(KeyError):
        svc.store.get_dataset("other-tenant", ds.id)
