import asyncio

from agastya.agent import AgastyaAgent
from agastya.config import AgastyaConfig
from agastya.models import ActionType, AgentAction, ExecutionMode, ScreenState


class _FakeClient:
    def __init__(self, actions):
        self.actions = list(actions)
        self.calls = 0

    async def plan_next_action(self, goal, screen, history):
        act = self.actions[self.calls]
        self.calls += 1
        return act


def test_agent_stops_on_safety_denial():
    cfg = AgastyaConfig(max_steps=5, step_delay=0.0, require_confirmation=True)
    fake = _FakeClient([
        AgentAction(type=ActionType.CLICK, x=0.5, y=0.5, reason="Click checkout pay button"),
        AgentAction(type=ActionType.DONE, reason="Should not reach"),
    ])
    agent = AgastyaAgent(cfg, client=fake)
    executed = []

    async def capture_fn():
        return ScreenState(image_base64="AA==", width=1440, height=900, active_app="Safari")

    async def execute_fn(action, mode):
        executed.append(action)
        return "ok"

    async def deny_fn(action, safety):
        return False

    history = asyncio.run(
        agent.run(
            goal="Buy item",
            mode=ExecutionMode.DRIVE,
            capture_fn=capture_fn,
            execute_fn=execute_fn,
            confirm_fn=deny_fn,
        )
    )
    assert len(history) == 1
    assert executed == []


def test_agent_completes_dry_run():
    cfg = AgastyaConfig(max_steps=5, step_delay=0.0)
    fake = _FakeClient([
        AgentAction(type=ActionType.OPEN_APP, text="Calculator", reason="Open Calculator"),
        AgentAction(type=ActionType.DONE, reason="Calculator is open"),
    ])
    agent = AgastyaAgent(cfg, client=fake)
    executed = []

    async def capture_fn():
        return ScreenState(image_base64="AA==", width=1440, height=900, active_app="Finder")

    async def execute_fn(action, mode):
        executed.append((action.type, mode))
        return "dry"

    history = asyncio.run(
        agent.run(
            goal="Open Calculator",
            mode=ExecutionMode.DRY_RUN,
            capture_fn=capture_fn,
            execute_fn=execute_fn,
        )
    )
    assert len(history) == 2
    assert executed == [(ActionType.OPEN_APP, ExecutionMode.DRY_RUN)]
