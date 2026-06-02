"""Northstar Python SDK.

    from northstar_sdk import NorthstarClient
    ns = NorthstarClient(factory="http://localhost:8001", brain="http://localhost:8002")
    ds = ns.factory.create_seed_dataset("acme", "seed", samples)
    job = ns.factory.run_generation(ds["id"], n_samples=200)
    result = ns.brain.invoke("acme", "inspect weld for defects", media=["mem://f.png"])
"""
from northstar_sdk.client import (
    BrainClient,
    FactoryClient,
    NorthstarClient,
    NorthstarError,
)

__version__ = "0.2.0"
__all__ = ["NorthstarClient", "FactoryClient", "BrainClient", "NorthstarError"]
