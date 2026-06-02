"""Reasoning stage - the chosen Nemotron model turns perception + context +
retrieved knowledge into a plan and a (possibly empty) set of tool calls. The
model only sees the tool schemas it is allowed to use."""
from __future__ import annotations

from libs.modeladapters.nemotron import Perception
from libs.schemas.agent import ToolCall

_SYSTEM = (
    "You are an on-prem industrial QC agent. Given perception and retrieved "
    "knowledge, decide the minimal safe action. Prefer notifying/flagging; only "
    "halt the line for high-severity defects. Never invent tool arguments."
)


def build_user_prompt(objective: str, perception: Perception, knowledge: list[dict]) -> str:
    dets = ", ".join(f"{d.label}({d.confidence})" for d in perception.detections) or "none"
    kb = "; ".join(k["text"] for k in knowledge) or "none"
    return (
        f"Objective: {objective}\n"
        f"Detections: {dets}\n"
        f"Min confidence: {perception.min_confidence}\n"
        f"Knowledge: {kb}\n"
        "Respond with a short plan and any tool calls."
    )


def parse_tool_calls(raw_tool_calls: list[dict], dry_run: bool) -> list[ToolCall]:
    calls: list[ToolCall] = []
    for tc in raw_tool_calls:
        name = tc.get("name") or tc.get("function", {}).get("name")
        args = tc.get("arguments") or tc.get("function", {}).get("arguments") or {}
        if isinstance(args, str):  # NIM may return JSON string args
            import json

            try:
                args = json.loads(args)
            except Exception:
                args = {}
        if name:
            calls.append(ToolCall(tool=name, arguments=args, dry_run=dry_run))
    return calls
