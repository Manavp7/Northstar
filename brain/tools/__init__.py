"""Tool layer for the agent. Every tool declares a JSON schema; arguments are
validated before execution. Actuating tools honor the kill-switch, the caller's
act permission, and dry-run (simulate-only)."""
from brain.tools.registry import ToolRegistry, get_tool_registry

__all__ = ["ToolRegistry", "get_tool_registry"]
