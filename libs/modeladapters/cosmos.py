"""Cosmos 3 world-foundation model adapters (Engine #1).

- CosmosPredict : text/image -> synthetic world data (generation).
- CosmosTransfer: domain randomization / sim-to-real variation.
- CosmosReason  : VLM critique -> plausibility score + auto-label + reject.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from libs.modeladapters.base import Adapter, Backend, feature_vector, seeded_rng


class GeneratedSample(BaseModel):
    uri: str
    seed: int
    prompt: str
    features: list[float] = Field(default_factory=list)
    # Ground-truth the generator knows because it created the scene.
    defect: bool = False


class Critique(BaseModel):
    plausibility: float  # 0..1; below threshold => auto-reject
    classes: list[str] = Field(default_factory=list)
    rationale: str = ""


class CosmosPredict(Adapter):
    """Cosmos Predict 2.5 - generate synthetic frames from a prompt + seed."""

    model_id = "cosmos-predict-2.5"

    def __init__(self, endpoint: str | None = None, backend: Backend | None = None, quality: str = "2b"):
        super().__init__(endpoint, backend)
        self.quality = quality  # '2b' fast iterate, '14b' final quality
        self.model_id = f"cosmos-predict-2.5-{quality}"

    def generate(self, prompt: str, seed: int, defect: bool) -> GeneratedSample:
        if self.backend == Backend.nim:
            data = self._post(
                "/infer",
                {"prompt": prompt, "seed": seed, "quality": self.quality},
            )
            return GeneratedSample(
                uri=data["artifact_uri"],
                seed=seed,
                prompt=prompt,
                features=data.get("features", feature_vector(prompt, seed)),
                defect=defect,
            )
        # Mock: deterministic synthetic frame descriptor (no GPU).
        rng = seeded_rng(self.model_id, prompt, seed)
        uri = f"mem://synthetic/{self.model_id}/{int(rng.integers(0, 1_000_000)):06d}.png"
        return GeneratedSample(
            uri=uri,
            seed=seed,
            prompt=prompt,
            features=feature_vector(self.model_id, prompt, seed),
            defect=defect,
        )


class CosmosTransfer(Adapter):
    """Cosmos Transfer 2.5 - apply a domain variation to a sample (lighting,
    weather, wear) to widen coverage and close the sim-to-real gap."""

    model_id = "cosmos-transfer-2.5"

    def transfer(self, sample: GeneratedSample, variation: str) -> GeneratedSample:
        if self.backend == Backend.nim:
            data = self._post(
                "/infer", {"source_uri": sample.uri, "variation": variation}
            )
            return GeneratedSample(
                uri=data["artifact_uri"],
                seed=sample.seed,
                prompt=f"{sample.prompt} [{variation}]",
                features=data.get("features", feature_vector(sample.uri, variation)),
                defect=sample.defect,
            )
        new_uri = sample.uri.replace(".png", f".{variation}.png")
        return GeneratedSample(
            uri=new_uri,
            seed=sample.seed,
            prompt=f"{sample.prompt} [{variation}]",
            features=feature_vector(sample.uri, variation),
            defect=sample.defect,
        )


class CosmosReason(Adapter):
    """Cosmos Reason 2 - reasoning VLM. Used two ways: (1) in the Factory to
    critique/auto-label/auto-reject synthetic samples; (2) in the Brain as a
    tool for physical-world spatial reasoning."""

    model_id = "cosmos-reason-2"

    def critique(self, sample: GeneratedSample) -> Critique:
        if self.backend == Backend.nim:
            data = self._post("/reason", {"image_uri": sample.uri, "task": "critique"})
            return Critique(**data)
        # Mock: plausibility derived deterministically; a fraction look off and
        # get auto-rejected, exactly as a real critique step would prune them.
        rng = seeded_rng(self.model_id, sample.uri)
        plausibility = round(float(rng.uniform(0.6, 1.0)), 3)
        classes = ["defect"] if sample.defect else ["nominal"]
        return Critique(
            plausibility=plausibility,
            classes=classes,
            rationale="auto-labelled by Cosmos Reason critique",
        )

    def spatial_reason(self, image_uri: str, question: str) -> dict:
        """Tool entrypoint for the Brain (Cosmos-Reason-as-tool)."""
        if self.backend == Backend.nim:
            return self._post("/reason", {"image_uri": image_uri, "task": question})
        rng = seeded_rng(self.model_id, image_uri, question)
        return {
            "answer": "weld bead continuous; minor spatter lower-left",
            "confidence": round(float(rng.uniform(0.7, 0.99)), 3),
        }
