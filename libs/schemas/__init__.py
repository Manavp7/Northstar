"""Shared Pydantic contracts for datasets, generation jobs, models, agent
traces, audit, and tool calls. These are the wire format for both engine APIs
and both SDKs."""
from libs.schemas.agent import (
    AgentRequest,
    AgentResult,
    AgentStep,
    StepKind,
    ToolCall,
    ToolResult,
)
from libs.schemas.audit import AuditEvent
from libs.schemas.common import (
    Provenance,
    TenantRef,
    utcnow,
)
from libs.schemas.dataset import (
    Dataset,
    DatasetKind,
    DatasetStats,
    Sample,
    SampleLabel,
)
from libs.schemas.eval import EvalReport, EvalThresholds, ReadinessGate
from libs.schemas.feedback import RuntimeMiss
from libs.schemas.generation import (
    GenerationJob,
    GenerationRequest,
    JobStatus,
)
from libs.schemas.model import ModelArtifact, ModelCard, ModelStage

__all__ = [
    "Provenance",
    "TenantRef",
    "utcnow",
    "Dataset",
    "DatasetKind",
    "DatasetStats",
    "Sample",
    "SampleLabel",
    "EvalReport",
    "EvalThresholds",
    "ReadinessGate",
    "GenerationJob",
    "GenerationRequest",
    "JobStatus",
    "ModelArtifact",
    "ModelCard",
    "ModelStage",
    "AgentRequest",
    "AgentResult",
    "AgentStep",
    "StepKind",
    "ToolCall",
    "ToolResult",
    "AuditEvent",
    "RuntimeMiss",
]
