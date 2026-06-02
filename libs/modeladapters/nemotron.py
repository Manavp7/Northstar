"""Nemotron 3 adapters (Engine #2).

- NemotronNanoOmni: fast multimodal perception (vision/audio/text -> structured).
- NemotronSuper   : balanced reasoning/planning + tool selection.
- NemotronUltra   : deepest reasoning for hard/ambiguous cases.

Super/Ultra expose an OpenAI-style chat ``complete`` so the NIM backend maps
straight onto NVIDIA's chat-completions endpoint.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from libs.modeladapters.base import Adapter, Backend, feature_vector, seeded_rng


class Detection(BaseModel):
    label: str
    confidence: float
    box: list[float] = Field(default_factory=list)  # [x,y,w,h] normalized


class Perception(BaseModel):
    detections: list[Detection] = Field(default_factory=list)
    transcript: str = ""
    caption: str = ""
    embedding: list[float] = Field(default_factory=list)
    # Lowest detection confidence; the router uses it to escalate.
    min_confidence: float = 1.0


class NemotronNanoOmni(Adapter):
    model_id = "nemotron-nano-3-omni"

    def perceive(
        self, media_uris: list[str], audio_uri: str | None = None, prompt: str = ""
    ) -> Perception:
        if self.backend == Backend.nim:
            data = self._post(
                "/perceive",
                {"media": media_uris, "audio": audio_uri, "prompt": prompt},
            )
            return Perception(**data)
        # Mock: deterministic detections from the media uris.
        dets: list[Detection] = []
        for uri in media_uris or ["mem://none"]:
            rng = seeded_rng(self.model_id, uri)
            is_defect = "defect" in uri or bool(rng.integers(0, 2))
            # 'ambiguous'/'lowconf' frames are deterministically low-confidence
            # so the human-in-the-loop + feedback path is demonstrable.
            if "ambiguous" in uri or "lowconf" in uri:
                conf = round(float(rng.uniform(0.4, 0.58)), 3)
            else:
                conf = round(float(rng.uniform(0.62, 0.99)), 3)
            dets.append(
                Detection(
                    label="defect" if is_defect else "nominal",
                    confidence=conf,
                    box=[round(float(rng.uniform(0, 0.5)), 3) for _ in range(2)] + [0.2, 0.2],
                )
            )
        transcript = "operator: inspect weld seam" if audio_uri else ""
        min_conf = min((d.confidence for d in dets), default=1.0)
        return Perception(
            detections=dets,
            transcript=transcript,
            caption="industrial weld inspection frame",
            embedding=feature_vector(self.model_id, *(media_uris or [])),
            min_confidence=min_conf,
        )


class _ChatModel(Adapter):
    def complete(self, system: str, user: str, tools: list[dict] | None = None) -> dict:
        if self.backend == Backend.nim:
            payload = {
                "model": self.model_id,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
            if tools:
                payload["tools"] = tools
            data = self._post("/chat/completions", payload)
            choice = data["choices"][0]["message"]
            return {
                "content": choice.get("content", ""),
                "tool_calls": choice.get("tool_calls", []),
            }
        # Mock: produce a deterministic plan narrative but leave tool selection
        # to the orchestrator's safety policy (so mock runs are safe + stable).
        # In real mode the NIM returns actual tool_calls which the orchestrator
        # prefers when they validate.
        rng = seeded_rng(self.model_id, system, user)
        content = (
            f"[{self.model_id}] assessed the objective against perception and "
            f"knowledge; recommending the minimal safe action "
            f"(plan confidence {round(float(rng.uniform(0.7, 0.98)), 2)})."
        )
        return {"content": content, "tool_calls": []}


class NemotronSuper(_ChatModel):
    model_id = "nemotron-super-3"


class NemotronUltra(_ChatModel):
    model_id = "nemotron-ultra-3"
