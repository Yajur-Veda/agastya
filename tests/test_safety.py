from agastya.models import ActionType, AgentAction
from agastya.safety import assess_action_safety


def test_destructive_shell_text_requires_confirmation():
    action = AgentAction(type=ActionType.TYPE, text="rm -rf ~/Downloads/important")
    res = assess_action_safety(action)
    assert res.requires_confirmation is True
    assert res.risk_level == "high"


def test_payment_reason_requires_confirmation():
    action = AgentAction(type=ActionType.CLICK, x=0.5, y=0.5, reason="Click Pay Now at checkout")
    res = assess_action_safety(action)
    assert res.requires_confirmation is True
    assert res.risk_level == "high"


def test_normal_click_is_low_risk():
    action = AgentAction(type=ActionType.CLICK, x=0.3, y=0.2, reason="Focus Safari address bar")
    res = assess_action_safety(action, active_app="Safari")
    assert res.requires_confirmation is False
    assert res.risk_level == "low"
