from __future__ import annotations

import asyncio
import time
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

    async def _plan_batch(
        self, goal: str, screen: ScreenState, history: List[AgentAction]
    ) -> List[AgentAction]:
        if hasattr(self.client, "plan_next_actions"):
            return await self.client.plan_next_actions(goal=goal, screen=screen, history=history)
        return [await self.client.plan_next_action(goal=goal, screen=screen, history=history)]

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
        step_num = 0

        try:
            while step_num < self.config.max_steps and not self._cancelled:
                t0 = time.perf_counter()
                screen = await capture_fn()
                cap_ms = int((time.perf_counter() - t0) * 1000)

                t1 = time.perf_counter()
                batch = await self._plan_batch(goal=goal, screen=screen, history=history)
                llm_ms = int((time.perf_counter() - t1) * 1000)

                if not batch:
                    break

                finished = False
                for idx, action in enumerate(batch):
                    if self._cancelled or step_num >= self.config.max_steps:
                        finished = True
                        break
                    step_num += 1
                    history.append(action)

                    if action.type == ActionType.DONE:
                        if on_step:
                            await on_step(step_num, action, f"Completed ({cap_ms}ms cap, {llm_ms}ms plan)")
                        finished = True
                        break

                    if action.type == ActionType.ASK_USER:
                        if on_step:
                            await on_step(step_num, action, f"Needs input: {action.text or action.reason}")
                        finished = True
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
                                await on_step(step_num, action, f"Blocked by safety gate: {safety.reason}")
                            finished = True
                            break

                    t2 = time.perf_counter()
                    outcome = await execute_fn(action, mode)
                    exec_ms = int((time.perf_counter() - t2) * 1000)
                    timing = f"[{cap_ms}ms cap | {llm_ms}ms plan | {exec_ms}ms exec]" if idx == 0 else f"[{exec_ms}ms exec]"
                    if on_step:
                        await on_step(step_num, action, f"{outcome} {timing}")

                if finished:
                    break
                await asyncio.sleep(self.config.step_delay)
        finally:
            if hasattr(self.client, "aclose"):
                await self.client.aclose()

        return history
