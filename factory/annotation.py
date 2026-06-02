"""Annotation stack integration (D1.2). Adapters for CVAT / Label Studio plus
inter-annotator agreement (IAA) scoring so the seed-labeling SOP is auditable.

Mock backend (default) simulates 3 annotators labeling each frame, with a small,
deterministic disagreement rate — enough to exercise the IAA math without a
running CVAT/Label Studio server. Real backends push tasks to / pull labels from
the live tool (imported lazily).
"""
from __future__ import annotations

from collections import Counter
from enum import Enum

from pydantic import BaseModel, Field

from libs.config import Mode, get_settings
from libs.modeladapters.base import Backend, seeded_rng


class AnnotationTool(str, Enum):
    cvat = "cvat"
    label_studio = "label_studio"


class AnnotationItem(BaseModel):
    item_id: str
    uri: str


class Annotation(BaseModel):
    item_id: str
    annotator: str
    label: str  # "defect" | "nominal"


class IAAReport(BaseModel):
    n_items: int
    annotators: list[str]
    percent_agreement: float
    fleiss_kappa: float
    consensus: dict[str, str] = Field(default_factory=dict)  # item_id -> majority label
    passed: bool
    threshold: float


# ---- inter-annotator agreement -------------------------------------------------
def fleiss_kappa(ratings: list[list[str]], categories: list[str]) -> float:
    """Fleiss' kappa for N items rated by the same number of raters each.

    ``ratings`` is one list of category labels per item. Returns 1.0 for perfect
    agreement, 0.0 for chance-level, can go negative for systematic disagreement.
    """
    n_items = len(ratings)
    if n_items == 0:
        return 1.0
    n_raters = len(ratings[0])
    if n_raters < 2:
        return 1.0
    k = len(categories)
    cat_index = {c: i for i, c in enumerate(categories)}

    # n_ij = number of raters who assigned item i to category j
    counts = [[0] * k for _ in range(n_items)]
    for i, item in enumerate(ratings):
        for label in item:
            counts[i][cat_index[label]] += 1

    # P_i = agreement for item i
    p_items = []
    for i in range(n_items):
        s = sum(counts[i][j] * (counts[i][j] - 1) for j in range(k))
        p_items.append(s / (n_raters * (n_raters - 1)))
    p_bar = sum(p_items) / n_items

    # p_j = proportion of all assignments to category j
    total = n_items * n_raters
    p_cats = [sum(counts[i][j] for i in range(n_items)) / total for j in range(k)]
    p_e = sum(p * p for p in p_cats)

    if p_e >= 1.0:
        return 1.0
    return round((p_bar - p_e) / (1 - p_e), 4)


def percent_agreement(ratings: list[list[str]]) -> float:
    if not ratings:
        return 1.0
    agree = sum(1 for item in ratings if len(set(item)) == 1)
    return round(agree / len(ratings), 4)


def majority_label(item: list[str]) -> str:
    return Counter(item).most_common(1)[0][0]


# ---- annotation stack ----------------------------------------------------------
class AnnotationStack:
    """Push items to a labeling tool, pull back per-annotator labels, score IAA."""

    tool: AnnotationTool
    _categories = ["defect", "nominal"]

    def __init__(
        self,
        project: str,
        *,
        annotators: int = 3,
        disagreement_rate: float = 0.08,
        iaa_threshold: float = 0.6,
        backend: Backend | None = None,
        endpoint: str | None = None,
    ) -> None:
        self.project = project
        self.annotators = annotators
        self.disagreement_rate = disagreement_rate
        self.iaa_threshold = iaa_threshold
        self.endpoint = endpoint
        if backend is not None:
            self.backend = backend
        else:
            self.backend = Backend.nim if get_settings().mode == Mode.real else Backend.mock

    def collect(self, items: list[AnnotationItem], truth: dict[str, str] | None = None) -> list[Annotation]:
        """Return one Annotation per (item, annotator).

        In mock mode each annotator agrees with the (known) ground truth except
        for a deterministic slice that flips — so IAA is realistic, not perfect.
        """
        if self.backend == Backend.nim:  # pragma: no cover - real-mode only
            return self._collect_real(items)
        truth = truth or {}
        out: list[Annotation] = []
        annotators = [f"annot-{i+1}" for i in range(self.annotators)]
        for item in items:
            base = truth.get(item.item_id, "nominal")
            for a in annotators:
                rng = seeded_rng(self.project, item.item_id, a)
                label = base
                if float(rng.random()) < self.disagreement_rate:
                    label = "nominal" if base == "defect" else "defect"
                out.append(Annotation(item_id=item.item_id, annotator=a, label=label))
        return out

    def _collect_real(self, items: list[AnnotationItem]) -> list[Annotation]:  # pragma: no cover
        if self.tool == AnnotationTool.cvat:
            self._require("cvat_sdk", "cvat-sdk")
        else:
            self._require("label_studio_sdk", "label-studio-sdk")
        raise NotImplementedError("wire to the labeling tool's task API at install time")

    @staticmethod
    def _require(module: str, pip_name: str):  # pragma: no cover - real-mode only
        try:
            __import__(module)
        except ImportError as e:
            raise RuntimeError(f"annotation stack needs '{pip_name}' for real mode") from e

    def iaa(self, annotations: list[Annotation]) -> IAAReport:
        by_item: dict[str, list[Annotation]] = {}
        for a in annotations:
            by_item.setdefault(a.item_id, []).append(a)
        annotators = sorted({a.annotator for a in annotations})
        ratings = [[a.label for a in by_item[i]] for i in by_item]
        kappa = fleiss_kappa(ratings, self._categories)
        consensus = {i: majority_label([a.label for a in by_item[i]]) for i in by_item}
        return IAAReport(
            n_items=len(by_item),
            annotators=annotators,
            percent_agreement=percent_agreement(ratings),
            fleiss_kappa=kappa,
            consensus=consensus,
            passed=kappa >= self.iaa_threshold,
            threshold=self.iaa_threshold,
        )


class CVATStack(AnnotationStack):
    tool = AnnotationTool.cvat


class LabelStudioStack(AnnotationStack):
    tool = AnnotationTool.label_studio
