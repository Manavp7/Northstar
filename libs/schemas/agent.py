from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class StepKind(str, Enum):
    perceive = "perceive"
    reason = "reason"
    plan = "plan"
    tool = "tool"
    act = "act"


class ToolCall(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    # When true the tool simulates and never actuates (D2.3 dry-run).
    dry_run: bool = False


class ToolResult(BaseModel):
    tool: str
    ok: bool
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    simulated: bool = False
    blocked: bool = False  # kill-switch or guardrail blocked the action


class AgentStep(BaseModel):
    kind: StepKind
    summary: str
    model: str | None = None  # which model the router picked
    latency_ms: float = 0.0
    tool_call: ToolCall | None = None
    tool_result: ToolResult | None = None
    confidence: float = 1.0
    at: datetime = Field(default_factory=utcnow)


class AgentRequest(BaseModel):
    tenant_id: str
    objective: str = Field(description="What the agent should accomplish")
    # Multimodal inputs for Nano Omni perception (URIs to clips/images/docs).
    media_uris: list[str] = Field(default_factory=list)
    audio_uri: str | None = None
    # If true, no physical action executes; everything is simulated (D2.3).
    dry_run: bool = False
    # Tools the caller permits for this run.
    allowed_tools: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    run_id: str
    tenant_id: str
    objective: str
    steps: list[AgentStep] = Field(default_factory=list)
    final: str = ""
    success: bool = True
    needs_human: bool = False  # low-confidence / high-risk -> human-in-loop
    created_at: datetime = Field(default_factory=utcnow)
