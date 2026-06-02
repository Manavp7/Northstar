"""Security spine: guardrails (input/output filtering, prompt-injection + PII),
model supply-chain (sign + SBOM), and a red-team harness. Used by the Brain at
runtime and by CI at build time."""
from security.guardrails import GuardrailResult, check_input, check_output, scrub_pii

__all__ = ["GuardrailResult", "check_input", "check_output", "scrub_pii"]
