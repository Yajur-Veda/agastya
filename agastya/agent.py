from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, List, Optional

from .config import AgastyaConfig
from .models import ActionType, AgentAction, ExecutionMode, SafetyAssessment, ScreenState
from .providers import ModelClient
from .safety import assess_action_safety

ConfirmCallback = Callable[[AgentAction, SafetyAssessment], Awaitable[bool]]
StepCallback = Callable[[int, AgentAction, str], Awaitable[None]]


class AgastyaAgent:
    """Core screen-and-voice computer-use loop for Agastya."""

    def __init__(self, config: AgastyaConfig, client: Optional[ModelClient] = None) -> None:
        self.config = config
        self.client = client or ModelClient(config)
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    async def run(
        self,
        goal: str,
        mode: ExecutionMode,
        capture_fn: Callable[[], Awaitable[ScreenState]],
        execute_fn: Callable[[AgentAction, ExecutionMode], Awaitable[str]],
        confirm_fn: Optional[ConfirmCallback] = None,
        on_step: Optional[StepCallback] = None,
    ) -> List[AgentAction]:
        self._cancelled = False
        history: List[AgentAction] = []

        for step in range(1, self.config.max_steps + 1):
            if self._cancelled:
                break

            screen = await capture_fn()
            action = await self.client.plan_next_action(goal=goal, screen=screen, history=history)
            history.append(action)

            if action.type == ActionType.DONE:
                if on_step:
                    await on_step(step, action, "Completed")
                break

            if action.type == ActionType.ASK_USER:
                if on_step:
                    await on_step(step, action, f"Needs input: {action.text or action.reason}")
                break

            safety = assess_action_safety(action, active_app=screen.active_app)
            if (
                safety.requires_confirmation
                and self.config.require_confirmation
                and mode == ExecutionMode.DRIVE
            ):
                approved = False
                if confirm_fn is not None:
                    approved = await confirm_fn(action, safety)
                if not approved:
                    if on_step:
                        await on_step(step, action, f"Blocked by safety gate: {safety.reason}")
                    break

            outcome = await execute_fn(action, mode)
            if on_step:
                await on_step(step, action, outcome)

            await asyncio.sleep(self.config.step_delay)

        return history
