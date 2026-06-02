"""Compute runner: fan work out across a local thread pool (default) or a Ray
cluster (real scale-out), behind a tiny map/submit interface."""
from libs.compute.runner import ComputeRunner, get_compute_runner

__all__ = ["ComputeRunner", "get_compute_runner"]
