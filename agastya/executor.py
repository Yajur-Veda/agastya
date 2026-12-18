from __future__ import annotations

import asyncio
import subprocess
from typing import Callable, Optional

from .models import ActionType, AgentAction, ExecutionMode


class LocalMacExecutor:
    """Executes AgentActions on macOS for standalone CLI mode.

    When running via the native Swift Agastya.app companion, the Swift app executes
    actions directly with CGEvent and ScreenCaptureKit.
    """

    def __init__(self, screen_width: int = 1440, screen_height: int = 900) -> None:
        self.screen_width = screen_width
        self.screen_height = screen_height

    def resolve_coords(self, action: AgentAction) -> tuple[int, int]:
        x = action.x if action.x is not None else 0.5
        y = action.y if action.y is not None else 0.5
        if action.normalized:
            return int(x * self.screen_width), int(y * self.screen_height)
        return int(x), int(y)

    async def execute(
        self,
        action: AgentAction,
        mode: ExecutionMode,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> str:
        log = log_fn or (lambda msg: None)

        if mode == ExecutionMode.DRY_RUN:
            msg = f"[DRY-RUN] Would execute {action.type.value}: {action.reason or action.text or ''}"
            log(msg)
            return msg

        if mode == ExecutionMode.GUIDE:
            px, py = self.resolve_coords(action)
            msg = f"[GUIDE] {action.type.value} at ({px}, {py}) — {action.reason or action.text or ''}"
            log(msg)
            return msg

        if action.type == ActionType.WAIT:
            await asyncio.sleep(max(0.1, min(action.seconds, 10.0)))
            return f"Waited {action.seconds}s"

        if action.type == ActionType.OPEN_APP and action.text:
            subprocess.run(["open", "-a", action.text], check=False)
            await asyncio.sleep(0.8)
            return f"Opened app {action.text}"

        if action.type == ActionType.TYPE and action.text:
            escaped = action.text.replace("\\", "\\\\").replace('"', '\\"')
            subprocess.run(
                ["osascript", "-e", f'tell application "System Events" to keystroke "{escaped}"'],
                check=False,
            )
            return f"Typed text ({len(action.text)} chars)"

        if action.type == ActionType.HOTKEY and action.keys:
            self._run_hotkey(action.keys)
            return f"Pressed hotkey {'+'.join(action.keys)}"

        if action.type in (ActionType.CLICK, ActionType.DOUBLE_CLICK, ActionType.RIGHT_CLICK, ActionType.MOVE):
            px, py = self.resolve_coords(action)
            self._quartz_mouse(action.type, px, py)
            return f"{action.type.value} at ({px}, {py})"

        if action.type == ActionType.SCROLL:
            self._quartz_scroll(int(action.dx), int(action.dy))
            return f"Scrolled ({action.dx}, {action.dy})"

        return f"No-op for {action.type.value}"

    def _run_hotkey(self, keys: list[str]) -> None:
        modifiers = []
        main_key = ""
        mod_map = {
            "cmd": "command down",
            "command": "command down",
            "ctrl": "control down",
            "control": "control down",
            "alt": "option down",
            "option": "option down",
            "shift": "shift down",
        }
        for k in keys:
            low = k.lower().strip()
            if low in mod_map:
                modifiers.append(mod_map[low])
            else:
                main_key = low

        if not main_key:
            return
        using_clause = f" using {{{', '.join(modifiers)}}}" if modifiers else ""
        if main_key in {"return", "enter"}:
            script = f'tell application "System Events" to key code 36{using_clause}'
        elif main_key in {"space"}:
            script = f'tell application "System Events" to key code 49{using_clause}'
        elif main_key in {"esc", "escape"}:
            script = f'tell application "System Events" to key code 53{using_clause}'
        elif main_key in {"tab"}:
            script = f'tell application "System Events" to key code 48{using_clause}'
        else:
            escaped = main_key.replace('"', '\\"')
            script = f'tell application "System Events" to keystroke "{escaped}"{using_clause}'
        subprocess.run(["osascript", "-e", script], check=False)

    def _quartz_mouse(self, action_type: ActionType, x: int, y: int) -> None:
        swift_snippet = f"""
import CoreGraphics
let pt = CGPoint(x: {x}, y: {y})
if let move = CGEvent(mouseEventSource: nil, mouseType: .mouseMoved, mouseCursorPosition: pt, mouseButton: .left) {{
    move.post(tap: .cghidEventTap)
}}
"""
        if action_type == ActionType.CLICK:
            swift_snippet += f"""
if let down = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: pt, mouseButton: .left),
   let up = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: pt, mouseButton: .left) {{
    down.post(tap: .cghidEventTap)
    up.post(tap: .cghidEventTap)
}}
"""
        elif action_type == ActionType.RIGHT_CLICK:
            swift_snippet += f"""
if let down = CGEvent(mouseEventSource: nil, mouseType: .rightMouseDown, mouseCursorPosition: pt, mouseButton: .right),
   let up = CGEvent(mouseEventSource: nil, mouseType: .rightMouseUp, mouseCursorPosition: pt, mouseButton: .right) {{
    down.post(tap: .cghidEventTap)
    up.post(tap: .cghidEventTap)
}}
"""
        elif action_type == ActionType.DOUBLE_CLICK:
            swift_snippet += f"""
for count in 1...2 {{
    if let down = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: pt, mouseButton: .left),
       let up = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: pt, mouseButton: .left) {{
        down.setIntegerValueField(.mouseEventClickState, value: Int64(count))
        up.setIntegerValueField(.mouseEventClickState, value: Int64(count))
        down.post(tap: .cghidEventTap)
        up.post(tap: .cghidEventTap)
    }}
}}
"""
        subprocess.run(["swift", "-e", swift_snippet], check=False)

    def _quartz_scroll(self, dx: int, dy: int) -> None:
        swift_snippet = f"""
import CoreGraphics
if let ev = CGEvent(scrollWheelEvent2Source: nil, units: .pixel, wheelCount: 2, wheel1: {dy}, wheel2: {dx}, wheel3: 0) {{
    ev.post(tap: .cghidEventTap)
}}
"""
        subprocess.run(["swift", "-e", swift_snippet], check=False)
