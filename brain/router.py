"""Complexity-based model router. Cheap models handle the common case; hard or
low-confidence cases escalate to bigger reasoners. This is the cost/latency
lever - most traffic never touches Ultra."""
from __future__ import annotations

from libs.modeladapters import get_nemotron_super, get_nemotron_ultra
from libs.modeladapters.nemotron import Perception

_HARD_KEYWORDS = ("root cause", "investigate", "why", "ambiguous", "explain", "diagnose")
LOW_CONFIDENCE = 0.7


def choose_reasoner(objective: str, perception: Perception) -> str:
    """Return 'super' or 'ultra'. Escalate to Ultra when perception confidence
    is low or the objective is open-ended/diagnostic."""
    if perception.min_confidence < LOW_CONFIDENCE:
        return "ultra"
    if any(k in objective.lower() for k in _HARD_KEYWORDS):
        return "ultra"
    return "super"


def get_reasoner(name: str):
    return get_nemotron_ultra() if name == "ultra" else get_nemotron_super()
