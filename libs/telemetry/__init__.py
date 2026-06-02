"""Prometheus metrics + usage metering (per GPU-hour, per agent-run, per seat),
plus structured logging. Mounted at /metrics on each engine."""
from libs.telemetry.consent import ConsentRegistry, get_consent_registry
from libs.telemetry.metering import Meter, get_meter
from libs.telemetry.metrics import (
    AGENT_RUNS,
    DISTILL_RUNS,
    GENERATION_JOBS,
    INFERENCE_LATENCY,
    PERCEPTION_CACHE,
    REGISTRY,
    TOOL_CALLS,
    get_logger,
    metrics_response,
    observe,
)

__all__ = [
    "Meter",
    "get_meter",
    "ConsentRegistry",
    "get_consent_registry",
    "AGENT_RUNS",
    "DISTILL_RUNS",
    "GENERATION_JOBS",
    "INFERENCE_LATENCY",
    "PERCEPTION_CACHE",
    "REGISTRY",
    "TOOL_CALLS",
    "get_logger",
    "metrics_response",
    "observe",
]
