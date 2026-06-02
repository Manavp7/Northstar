from brain.service import get_brain_service
from libs.rbac_audit import Principal
from libs.schemas.agent import AgentRequest


def test_high_confidence_defect_actuates():
    brain = get_brain_service()
    res = brain.invoke(
        AgentRequest(tenant_id="tb", objective="inspect weld for defects",
                     media_uris=["mem://line/defect_clear_aa.png"]),
        Principal(tenant_id="tb"),
    )
    tools = [s.tool_call.tool for s in res.steps if s.tool_call]
    assert "flag_defect" in tools
    assert not res.needs_human


def test_low_confidence_routes_to_human_and_feeds_back():
    brain = get_brain_service()
    before = len(brain.feedback.peek())
    res = brain.invoke(
        AgentRequest(tenant_id="tb", objective="inspect weld for defects",
                     media_uris=["mem://line/ambiguous_defect_zz.png"]),
        Principal(tenant_id="tb"),
    )
    assert res.needs_human
    # actuating tools must be simulated only
    for s in res.steps:
        if s.tool_result and s.tool_call and s.tool_call.tool in {"halt_line", "flag_defect"}:
            assert s.tool_result.simulated
    assert len(brain.feedback.peek()) == before + 1


def test_killswitch_blocks_actuation():
    brain = get_brain_service()
    brain.killswitch.engage("tk")
    try:
        res = brain.invoke(
            AgentRequest(tenant_id="tk", objective="inspect weld for defects",
                         media_uris=["mem://line/defect_clear_bb.png"]),
            Principal(tenant_id="tk"),
        )
        blocked = [s for s in res.steps if s.tool_result and s.tool_result.blocked]
        assert blocked, "kill-switch should block at least one actuating call"
        assert not res.success
    finally:
        brain.killswitch.release("tk")
