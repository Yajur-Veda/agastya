from __future__ import annotations

import asyncio
import ctypes
import ctypes.util
import subprocess
from typing import Callable, Optional

from .models import ActionType, AgentAction, ExecutionMode

# CoreGraphics constants
_kCGHIDEventTap = 0
_kCGMouseButtonLeft = 0
_kCGMouseButtonRight = 1
_kCGEventLeftMouseDown = 1
_kCGEventLeftMouseUp = 2
_kCGEventRightMouseDown = 3
_kCGEventRightMouseUp = 4
_kCGEventMouseMoved = 5
_kCGScrollEventUnitPixel = 0
_kCGMouseEventClickState = 1


class _CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


def _load_coregraphics():
    path = ctypes.util.find_library("CoreGraphics")
    if not path:
        return None
    cg = ctypes.CDLL(path)
    cg.CGEventCreateMouseEvent.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        _CGPoint,
        ctypes.c_uint32,
    ]
    cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
    cg.CGEventCreateScrollWheelEvent.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    cg.CGEventCreateScrollWheelEvent.restype = ctypes.c_void_p
    cg.CGEventSetIntegerValueField.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int64,
    ]
    cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    cg.CFRelease.argtypes = [ctypes.c_void_p]
    return cg


_CG = _load_coregraphics()


class LocalMacExecutor:
    """Zero-subprocess CoreGraphics executor for standalone CLI mode."""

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
            await asyncio.sleep(max(0.05, min(action.seconds, 10.0)))
            return f"Waited {action.seconds}s"

        if action.type == ActionType.OPEN_APP and action.text:
            await asyncio.to_thread(subprocess.run, ["open", "-a", action.text], check=False)
            await asyncio.sleep(0.4)
            return f"Opened app {action.text}"

        if action.type == ActionType.TYPE and (action.text or action.submit):
            lines: list[str] = []
            if action.text:
                normalized_text = action.text.replace("\r\n", "\n").replace("\r", "\n")
                for idx, part in enumerate(normalized_text.split("\n")):
                    if idx > 0:
                        lines.append('tell application "System Events" to key code 36')
                    if part:
                        escaped = part.replace("\\", "\\\\").replace('"', '\\"').replace("\t", "    ")
                        lines.append(f'tell application "System Events" to keystroke "{escaped}"')
            if action.submit:
                lines.append('tell application "System Events" to key code 36')
            if lines:
                await asyncio.to_thread(subprocess.run, ["osascript", "-e", "\n".join(lines)], check=False)
            return f"Typed text ({len(action.text or '')} chars)" + (" + Enter" if action.submit else "")

        if action.type == ActionType.HOTKEY and action.keys:
            await asyncio.to_thread(self._run_hotkey, action.keys)
            return f"Pressed hotkey {'+'.join(action.keys)}"

        if action.type in (ActionType.CLICK, ActionType.DOUBLE_CLICK, ActionType.RIGHT_CLICK, ActionType.MOVE):
            if _CG is None:
                return "CoreGraphics unavailable"
            px, py = self.resolve_coords(action)
            self._quartz_mouse(action.type, px, py)
            return f"{action.type.value} at ({px}, {py})"

        if action.type == ActionType.SCROLL:
            if _CG is None:
                return "CoreGraphics unavailable"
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
        key_codes = {
            "return": 36,
            "enter": 36,
            "space": 49,
            "esc": 53,
            "escape": 53,
            "tab": 48,
            "backspace": 51,
            "delete": 51,
            "left": 123,
            "right": 124,
            "down": 125,
            "up": 126,
        }
        if main_key in key_codes:
            script = f'tell application "System Events" to key code {key_codes[main_key]}{using_clause}'
        else:
            escaped = main_key.replace("\\", "\\\\").replace('"', '\\"')
            script = f'tell application "System Events" to keystroke "{escaped}"{using_clause}'
        subprocess.run(["osascript", "-e", script], check=False)

    def _post_mouse(self, event_type: int, x: int, y: int, button: int, click_state: int = 0) -> None:
        if _CG is None:
            return
        ev = _CG.CGEventCreateMouseEvent(None, event_type, _CGPoint(float(x), float(y)), button)
        if ev:
            if click_state > 0:
                _CG.CGEventSetIntegerValueField(ev, _kCGMouseEventClickState, click_state)
            _CG.CGEventPost(_kCGHIDEventTap, ev)
            _CG.CFRelease(ev)

    def _quartz_mouse(self, action_type: ActionType, x: int, y: int) -> None:
        self._post_mouse(_kCGEventMouseMoved, x, y, _kCGMouseButtonLeft)
        if action_type == ActionType.CLICK:
            self._post_mouse(_kCGEventLeftMouseDown, x, y, _kCGMouseButtonLeft)
            self._post_mouse(_kCGEventLeftMouseUp, x, y, _kCGMouseButtonLeft)
        elif action_type == ActionType.RIGHT_CLICK:
            self._post_mouse(_kCGEventRightMouseDown, x, y, _kCGMouseButtonRight)
            self._post_mouse(_kCGEventRightMouseUp, x, y, _kCGMouseButtonRight)
        elif action_type == ActionType.DOUBLE_CLICK:
            for count in (1, 2):
                self._post_mouse(_kCGEventLeftMouseDown, x, y, _kCGMouseButtonLeft, count)
                self._post_mouse(_kCGEventLeftMouseUp, x, y, _kCGMouseButtonLeft, count)

    def _quartz_scroll(self, dx: int, dy: int) -> None:
        if _CG is None:
            return
        ev = _CG.CGEventCreateScrollWheelEvent(None, _kCGScrollEventUnitPixel, 2, int(dy), int(dx))
        if ev:
            _CG.CGEventPost(_kCGHIDEventTap, ev)
            _CG.CFRelease(ev)
