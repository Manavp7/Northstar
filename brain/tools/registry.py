from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator

from libs.modeladapters import get_cosmos_reason
from libs.schemas.agent import ToolCall, ToolResult
from libs.telemetry import TOOL_CALLS

Handler = Callable[[str, dict[str, Any], bool], dict[str, Any]]


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema (draft 2020-12)
    handler: Handler
    # actuating tools change the physical world; subject to kill-switch + perm.
    actuating: bool = False
    _validator: Draft202012Validator = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._validator = Draft202012Validator(self.parameters)

    def validate(self, args: dict[str, Any]) -> list[str]:
        return [e.message for e in self._validator.iter_errors(args)]

    def openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._register_builtins()

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list(self) -> list[Tool]:
        return list(self._tools.values())

    def schemas(self, allowed: list[str] | None = None) -> list[dict]:
        tools = self._tools.values()
        if allowed:
            tools = [t for t in tools if t.name in allowed]
        return [t.openai_schema() for t in tools]

    def execute(
        self,
        call: ToolCall,
        *,
        tenant_id: str,
        actuation_allowed: bool,
        killswitch_engaged: bool,
    ) -> ToolResult:
        tool = self._tools.get(call.tool)
        if not tool:
            TOOL_CALLS.labels(tool=call.tool, result="unknown").inc()
            return ToolResult(tool=call.tool, ok=False, error="unknown tool")

        errors = tool.validate(call.arguments)
        if errors:  # strict schema validation - never call a tool with bad args
            TOOL_CALLS.labels(tool=call.tool, result="invalid_args").inc()
            return ToolResult(tool=call.tool, ok=False, error="; ".join(errors))

        # Safety gates for anything that touches the physical world.
        if tool.actuating:
            if killswitch_engaged:
                TOOL_CALLS.labels(tool=call.tool, result="blocked_killswitch").inc()
                return ToolResult(tool=call.tool, ok=False, blocked=True, error="kill-switch engaged")
            simulate = call.dry_run or not actuation_allowed
            try:
                out = tool.handler(tenant_id, call.arguments, simulate)
            except Exception as e:  # noqa: BLE001
                TOOL_CALLS.labels(tool=call.tool, result="error").inc()
                return ToolResult(tool=call.tool, ok=False, error=str(e))
            TOOL_CALLS.labels(tool=call.tool, result="simulated" if simulate else "executed").inc()
            return ToolResult(tool=call.tool, ok=True, output=out, simulated=simulate)

        # Non-actuating tools (read-only) always run.
        try:
            out = tool.handler(tenant_id, call.arguments, call.dry_run)
        except Exception as e:  # noqa: BLE001
            TOOL_CALLS.labels(tool=call.tool, result="error").inc()
            return ToolResult(tool=call.tool, ok=False, error=str(e))
        TOOL_CALLS.labels(tool=call.tool, result="ok").inc()
        return ToolResult(tool=call.tool, ok=True, output=out)

    # ---- built-in tools ----
    def _register_builtins(self) -> None:
        def halt_line(tenant_id: str, args: dict, simulate: bool) -> dict:
            return {
                "halted": not simulate,
                "line_id": args.get("line_id", "line-1"),
                "reason": args["reason"],
            }

        def flag_defect(tenant_id: str, args: dict, simulate: bool) -> dict:
            return {
                "flagged": not simulate,
                "sample_uri": args["sample_uri"],
                "severity": args.get("severity", "medium"),
            }

        def notify_operator(tenant_id: str, args: dict, simulate: bool) -> dict:
            return {"delivered": True, "channel": args.get("channel", "ops"), "message": args["message"]}

        def cosmos_reason_tool(tenant_id: str, args: dict, simulate: bool) -> dict:
            return get_cosmos_reason().spatial_reason(args["image_uri"], args.get("question", "describe"))

        def query_knowledge(tenant_id: str, args: dict, simulate: bool) -> dict:
            from brain.memory import get_memory

            hits = get_memory().query(tenant_id, args["query"], k=int(args.get("k", 3)))
            return {"results": hits}

        self.register(Tool(
            name="halt_line",
            description="Stop a production line. Actuating: requires act permission and respects the kill-switch.",
            parameters={
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "minLength": 1},
                    "line_id": {"type": "string"},
                },
                "required": ["reason"],
                "additionalProperties": False,
            },
            handler=halt_line,
            actuating=True,
        ))
        self.register(Tool(
            name="flag_defect",
            description="Record a defect against a sample for human review.",
            parameters={
                "type": "object",
                "properties": {
                    "sample_uri": {"type": "string", "minLength": 1},
                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                "required": ["sample_uri"],
                "additionalProperties": False,
            },
            handler=flag_defect,
            actuating=True,
        ))
        self.register(Tool(
            name="notify_operator",
            description="Send a message to the operator console (read-only side effect).",
            parameters={
                "type": "object",
                "properties": {
                    "message": {"type": "string", "minLength": 1},
                    "channel": {"type": "string"},
                },
                "required": ["message"],
                "additionalProperties": False,
            },
            handler=notify_operator,
            actuating=False,
        ))
        self.register(Tool(
            name="cosmos_reason",
            description="Ask Cosmos Reason a spatial/physical question about an image (Cosmos-Reason-as-tool).",
            parameters={
                "type": "object",
                "properties": {
                    "image_uri": {"type": "string", "minLength": 1},
                    "question": {"type": "string"},
                },
                "required": ["image_uri"],
                "additionalProperties": False,
            },
            handler=cosmos_reason_tool,
            actuating=False,
        ))
        self.register(Tool(
            name="query_knowledge",
            description="Retrieve relevant knowledge snippets from RAG memory.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "minLength": 1},
                    "k": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
            handler=query_knowledge,
            actuating=False,
        ))


@lru_cache
def get_tool_registry() -> ToolRegistry:
    return ToolRegistry()
