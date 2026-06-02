"""The agent loop: perceive -> retrieve -> reason/route -> plan -> act. Every
step is appended to the AgentResult and written to the audit chain. A safety
policy decides actuation; low confidence triggers human-in-the-loop (simulate
only) and emits privacy-safe feedback to the Factory."""
from __future__ import annotations

import time
import uuid

from brain import reasoning, router
from brain.feedback import get_feedback_buffer
from brain.killswitch import get_killswitch
from brain.memory import get_memory
from brain.perception import perceive
from brain.tools import get_tool_registry
from libs.modeladapters.nemotron import Perception
from libs.rbac_audit import RBAC, Permission, Principal, get_audit_chain
from libs.schemas.agent import AgentRequest, AgentResult, AgentStep, StepKind, ToolCall
from libs.schemas.feedback import RuntimeMiss
from libs.telemetry import AGENT_RUNS, INFERENCE_LATENCY, get_meter, observe
from security.guardrails import check_input

HUMAN_FLOOR = 0.6          # below this, escalate to a human (simulate only)
HIGH_SEVERITY_CONF = 0.85  # confident defect -> may halt the line


def _decide_actions(perception: Perception, media_uris: list[str], allowed: set[str]) -> list[ToolCall]:
    """Safety policy translating perception into the minimal set of tool calls.
    In real mode the reasoner's own tool calls are preferred; this guarantees a
    sane, deterministic action even when the model returns none."""
    defects = [d for d in perception.detections if d.label == "defect"]
    sample_uri = media_uris[0] if media_uris else "mem://unknown"
    calls: list[ToolCall] = []
    if not defects:
        if "notify_operator" in allowed:
            calls.append(ToolCall(tool="notify_operator", arguments={"message": "QC pass: no defects detected"}))
        return calls
    top = max(defects, key=lambda d: d.confidence)
    if "flag_defect" in allowed:
        severity = "high" if top.confidence >= HIGH_SEVERITY_CONF else "medium"
        calls.append(ToolCall(tool="flag_defect", arguments={"sample_uri": sample_uri, "severity": severity}))
    if top.confidence >= HIGH_SEVERITY_CONF and "halt_line" in allowed:
        calls.append(ToolCall(tool="halt_line", arguments={"reason": "high-severity defect detected"}))
    elif "notify_operator" in allowed:
        calls.append(ToolCall(tool="notify_operator", arguments={"message": "defect flagged for review"}))
    return calls


def run_agent(req: AgentRequest, principal: Principal, active_model: str | None = None) -> AgentResult:
    audit = get_audit_chain()
    registry = get_tool_registry()
    killswitch = get_killswitch()
    meter = get_meter()
    result = AgentResult(run_id=uuid.uuid4().hex[:12], tenant_id=req.tenant_id, objective=req.objective)

    RBAC.enforce(principal, Permission.agent_invoke)
    engaged = killswitch.is_engaged(req.tenant_id)
    audit.record(tenant_id=req.tenant_id, actor=principal.subject, action="agent.invoke",
                 resource=result.run_id, detail={"objective": req.objective, "dry_run": req.dry_run})

    # 0) input guardrail: prompt-injection blocks actuation + routes to a human;
    # PII is scrubbed before the objective reaches any model.
    guard = check_input(req.objective)
    guardrail_blocked = not guard.allowed
    if guard.violations:
        result.steps.append(AgentStep(
            kind=StepKind.reason, summary=f"guardrail violations: {guard.violations}",
            confidence=0.0,
        ))
        audit.record(tenant_id=req.tenant_id, actor=principal.subject, action="agent.guardrail",
                     resource=result.run_id, detail={"violations": guard.violations, "blocked": guardrail_blocked})
    safe_objective = guard.sanitized or req.objective

    allowed = set(req.allowed_tools) or {t.name for t in registry.list()}

    # 1) perceive
    t0 = time.perf_counter()
    with observe(INFERENCE_LATENCY, model="nemotron-nano-3-omni", engine="brain"):
        perception = perceive(req.media_uris, req.audio_uri, safe_objective)
    result.steps.append(AgentStep(
        kind=StepKind.perceive, model="nemotron-nano-3-omni",
        summary=f"{len(perception.detections)} detection(s); min_conf={perception.min_confidence}",
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        confidence=perception.min_confidence,
    ))
    audit.record(tenant_id=req.tenant_id, action="agent.perceive", resource=result.run_id,
                 detail={"detections": len(perception.detections), "min_conf": perception.min_confidence})

    # 2) retrieve (RAG grounding)
    knowledge = get_memory().query(req.tenant_id, safe_objective, k=3)

    # 3) reason + route
    reasoner_name = router.choose_reasoner(safe_objective, perception)
    reasoner = router.get_reasoner(reasoner_name)
    user_prompt = reasoning.build_user_prompt(safe_objective, perception, knowledge)
    t1 = time.perf_counter()
    with observe(INFERENCE_LATENCY, model=reasoner.model_id, engine="brain"):
        raw = reasoner.complete(reasoning._SYSTEM, user_prompt, registry.schemas(list(allowed)))
    result.steps.append(AgentStep(
        kind=StepKind.reason, model=reasoner.model_id, summary=raw.get("content", ""),
        latency_ms=round((time.perf_counter() - t1) * 1000, 2), confidence=perception.min_confidence,
    ))
    audit.record(tenant_id=req.tenant_id, action="agent.reason", resource=result.run_id,
                 detail={"model": reasoner.model_id, "active_model": active_model})

    # 4) plan: prefer the model's valid tool calls, else the safety policy
    model_calls = [
        c for c in reasoning.parse_tool_calls(raw.get("tool_calls", []), req.dry_run)
        if registry.get(c.tool) and not registry.get(c.tool).validate(c.arguments) and c.tool in allowed
    ]
    planned = model_calls or _decide_actions(perception, req.media_uris, allowed)

    # Human-in-the-loop: low confidence OR a guardrail block -> simulate only
    # and flag for a human.
    needs_human = perception.min_confidence < HUMAN_FLOOR or guardrail_blocked
    result.needs_human = needs_human
    result.steps.append(AgentStep(
        kind=StepKind.plan, model=reasoner.model_id,
        summary=f"planned {len(planned)} action(s); needs_human={needs_human}; "
                f"guardrail_blocked={guardrail_blocked}",
        confidence=perception.min_confidence,
    ))

    actuation_allowed = (
        RBAC.check(principal, Permission.agent_act)
        and not req.dry_run
        and not needs_human
        and not guardrail_blocked
    )

    # 5) act
    all_ok = True
    for call in planned:
        if needs_human or req.dry_run:
            call.dry_run = True
        res = registry.execute(
            call, tenant_id=req.tenant_id,
            actuation_allowed=actuation_allowed, killswitch_engaged=engaged,
        )
        all_ok = all_ok and res.ok
        result.steps.append(AgentStep(
            kind=StepKind.act, summary=f"{call.tool} -> ok={res.ok} simulated={res.simulated} blocked={res.blocked}",
            tool_call=call, tool_result=res,
        ))
        audit.record(tenant_id=req.tenant_id, actor=principal.subject, action="agent.act",
                     resource=result.run_id,
                     detail={"tool": call.tool, "ok": res.ok, "simulated": res.simulated, "blocked": res.blocked})

    result.success = all_ok and not engaged
    result.final = raw.get("content", "") + (
        " [escalated to human]" if needs_human else ""
    )

    # 6) feedback to the Factory (seam) on low confidence / misses
    if needs_human:
        get_feedback_buffer().add(RuntimeMiss(
            tenant_id=req.tenant_id,
            failure_prompt=f"low-confidence {safe_objective}: ambiguous defect at conf {perception.min_confidence}",
            metadata={"min_confidence": perception.min_confidence, "n_detections": len(perception.detections)},
            embedding=perception.embedding,
            model_ref=active_model,
            confidence=perception.min_confidence,
        ))

    meter.add_agent_run(req.tenant_id)
    AGENT_RUNS.labels(tenant=req.tenant_id, outcome="needs_human" if needs_human else ("ok" if result.success else "fail")).inc()
    return result
