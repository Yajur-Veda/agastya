from agastya.models import ActionType, AgentAction


def test_action_roundtrip():
    raw = {
        "type": "click",
        "x": 0.25,
        "y": 0.75,
        "normalized": True,
        "reason": "Click search bar",
    }
    action = AgentAction.from_dict(raw)
    assert action.type == ActionType.CLICK
    assert action.x == 0.25
    assert action.y == 0.75
    assert action.to_dict()["type"] == "click"


def test_unknown_action_falls_back_to_wait():
    action = AgentAction.from_dict({"type": "teleport"})
    assert action.type == ActionType.WAIT
