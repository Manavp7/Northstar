from __future__ import annotations

import logging
import time
from contextlib import contextmanager

import structlog
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest

REGISTRY = CollectorRegistry()

GENERATION_JOBS = Counter(
    "northstar_generation_jobs_total",
    "Generation jobs by status",
    ["tenant", "status"],
    registry=REGISTRY,
)
AGENT_RUNS = Counter(
    "northstar_agent_runs_total",
    "Agent runs by outcome",
    ["tenant", "outcome"],
    registry=REGISTRY,
)
TOOL_CALLS = Counter(
    "northstar_tool_calls_total",
    "Tool calls by tool and result",
    ["tool", "result"],
    registry=REGISTRY,
)
INFERENCE_LATENCY = Histogram(
    "northstar_inference_latency_seconds",
    "Model inference latency",
    ["model", "engine"],
    registry=REGISTRY,
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)
PERCEPTION_CACHE = Counter(
    "northstar_perception_cache_total",
    "Perception cache lookups by result",
    ["result"],
    registry=REGISTRY,
)
DISTILL_RUNS = Counter(
    "northstar_distill_runs_total",
    "Distillation runs by result (Engine #3)",
    ["result"],
    registry=REGISTRY,
)


def metrics_response() -> tuple[bytes, str]:
    return generate_latest(REGISTRY), "text/plain; version=0.0.4; charset=utf-8"


@contextmanager
def observe(histogram: Histogram, **labels):
    start = time.perf_counter()
    try:
        yield
    finally:
        histogram.labels(**labels).observe(time.perf_counter() - start)


_configured = False


def get_logger(name: str = "northstar"):
    global _configured
    if not _configured:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        structlog.configure(
            processors=[
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.JSONRenderer(),
            ]
        )
        _configured = True
    return structlog.get_logger(name)
