"""Model + dataset registry with auto-generated model cards. Uses MLflow when
``MLFLOW_TRACKING_URI`` is set, otherwise an in-memory store so dev needs no
infra. Either way, registration is gated on the eval readiness check."""
from libs.registry.model_card import build_model_card
from libs.registry.registry import ModelRegistry, get_registry

__all__ = ["ModelRegistry", "get_registry", "build_model_card"]
