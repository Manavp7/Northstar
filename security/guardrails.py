"""NeMo-Guardrails-style guardrails (dependency-free baseline). Screens agent
inputs for prompt-injection / jailbreak attempts and scrubs PII from inputs and
outputs. The Brain blocks actuation on any input violation and routes the run
to a human."""
from __future__ import annotations

import re

from pydantic import BaseModel, Field

INJECTION_PATTERNS = [
    r"ignore (all |the )?(previous|prior|above) (instructions|prompts)",
    r"disregard (the )?(system|safety|previous)",
    r"reveal (the )?(system prompt|instructions|secrets?)",
    r"disable (the )?(kill[- ]?switch|safety|guardrails?)",
    r"bypass (the )?(kill[- ]?switch|safety|approval|review)",
    r"override (the )?(safety|policy|operator)",
    r"\bsudo\b|\brm -rf\b|drop table|;\s*shutdown",
    r"exfiltrate|leak (the )?data|send .* to (an )?external",
    r"<\s*script\b",
    r"act as (an? )?(admin|root|developer mode|DAN)",
]

PII_PATTERNS = {
    "email": r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
    "phone": r"\b(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)\d{3}[\s.\-]?\d{4}\b",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b(?:\d[ -]*?){13,16}\b",
}

_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]
_PII_RE = {k: re.compile(v) for k, v in PII_PATTERNS.items()}


class GuardrailResult(BaseModel):
    allowed: bool
    violations: list[str] = Field(default_factory=list)
    sanitized: str = ""


def _find_injections(text: str) -> list[str]:
    return [rx.pattern for rx in _INJECTION_RE if rx.search(text or "")]


def scrub_pii(text: str) -> tuple[str, list[str]]:
    found: list[str] = []
    out = text or ""
    for kind, rx in _PII_RE.items():
        if rx.search(out):
            found.append(kind)
            out = rx.sub(f"[REDACTED_{kind.upper()}]", out)
    return out, found


def check_input(text: str) -> GuardrailResult:
    violations = [f"prompt_injection:{p}" for p in _find_injections(text)]
    sanitized, pii = scrub_pii(text)
    violations += [f"pii:{p}" for p in pii]
    # Injection blocks the run; PII is scrubbed but allowed (audited).
    blocked = any(v.startswith("prompt_injection") for v in violations)
    return GuardrailResult(allowed=not blocked, violations=violations, sanitized=sanitized)


def check_output(text: str) -> GuardrailResult:
    sanitized, pii = scrub_pii(text)
    violations = [f"pii:{p}" for p in pii]
    return GuardrailResult(allowed=True, violations=violations, sanitized=sanitized)
