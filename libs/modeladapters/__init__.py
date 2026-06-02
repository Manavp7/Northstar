"""Adapter factory. Returns model adapters wired to the right NIM endpoint,
with the backend (mock|nim) chosen by NORTHSTAR_MODE. Engines call these and
never touch backend details."""
from libs.config import get_settings
from libs.modeladapters.base import Adapter, AdapterError, Backend, feature_vector
from libs.modeladapters.cosmos import (
    CosmosPredict,
    CosmosReason,
    CosmosTransfer,
    Critique,
    GeneratedSample,
)
from libs.modeladapters.nemotron import (
    Detection,
    NemotronNanoOmni,
    NemotronSuper,
    NemotronUltra,
    Perception,
)


def get_cosmos_predict(quality: str = "2b") -> CosmosPredict:
    return CosmosPredict(endpoint=get_settings().nim_cosmos_predict_endpoint, quality=quality)


def get_cosmos_transfer() -> CosmosTransfer:
    return CosmosTransfer(endpoint=get_settings().nim_cosmos_transfer_endpoint)


def get_cosmos_reason() -> CosmosReason:
    return CosmosReason(endpoint=get_settings().nim_cosmos_reason_endpoint)


def get_nemotron_nano() -> NemotronNanoOmni:
    return NemotronNanoOmni(endpoint=get_settings().nim_nemotron_nano_endpoint)


def get_nemotron_super() -> NemotronSuper:
    return NemotronSuper(endpoint=get_settings().nim_nemotron_super_endpoint)


def get_nemotron_ultra() -> NemotronUltra:
    return NemotronUltra(endpoint=get_settings().nim_nemotron_ultra_endpoint)


__all__ = [
    "Adapter",
    "AdapterError",
    "Backend",
    "feature_vector",
    "CosmosPredict",
    "CosmosTransfer",
    "CosmosReason",
    "Critique",
    "GeneratedSample",
    "NemotronNanoOmni",
    "NemotronSuper",
    "NemotronUltra",
    "Perception",
    "Detection",
    "get_cosmos_predict",
    "get_cosmos_transfer",
    "get_cosmos_reason",
    "get_nemotron_nano",
    "get_nemotron_super",
    "get_nemotron_ultra",
]
