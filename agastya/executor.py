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

_kCGEventFlagMaskShift = 0x00020000
_kCGEventFlagMaskControl = 0x00040000
_kCGEventFlagMaskAlternate = 0x00080000
_kCGEventFlagMaskCommand = 0x00100000

_KEY_CODES = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19,
    "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28,
    "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "return": 36,
    "enter": 36, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43,
    "/": 44, "n": 45, "m": 46, ".": 47, "tab": 48, "space": 49, "`": 50,
    "backspace": 51, "delete": 51, "esc": 53, "escape": 53,
    "left": 123, "right": 124, "down": 125, "up": 126,
}


class _CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


def _load_coregraphics():
    path = ctypes.util.find_library("CoreGraphics")
    if not path:
        return None
    cg = ctypes.CDLL(path)
    cg.CGEventCreateMouseEvent.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, _CGPoint, ctypes.c_uint32,
    ]
    cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
    cg.CGEventCreateScrollWheelEvent.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int32, ctypes.c_int32,
    ]
    cg.CGEventCreateScrollWheelEvent.restype = ctypes.c_void_p
    cg.CGEventCreateKeyboardEvent.argtypes = [
        ctypes.c_void_p, ctypes.c_uint16, ctypes.c_bool,
    ]
    cg.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p
    cg.CGEventKeyboardSetUnicodeString.argtypes = [
        ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_uint16),
    ]
    cg.CGEventSetFlags.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
    cg.CGEventSetIntegerValueField.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int64,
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
            await asyncio.sleep(0.35)
            return f"Opened app {action.text}"

        if action.type == ActionType.TYPE and (action.text or action.submit):
            if _CG is None:
                return "CoreGraphics unavailable"
            if action.text:
                self._quartz_type(action.text)
            if action.submit:
                self._quartz_key(36, 0)
            return f"Typed text ({len(action.text or '')} chars)" + (" + Enter" if action.submit else "")

        if action.type == ActionType.HOTKEY and action.keys:
            if _CG is None:
                return "CoreGraphics unavailable"
            self._run_hotkey(action.keys)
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

    def _quartz_key(self, key_code: int, flags: int) -> None:
        if _CG is None:
            return
        down = _CG.CGEventCreateKeyboardEvent(None, key_code, True)
        up = _CG.CGEventCreateKeyboardEvent(None, key_code, False)
        if down and up:
            if flags:
                _CG.CGEventSetFlags(down, flags)
                _CG.CGEventSetFlags(up, flags)
            _CG.CGEventPost(_kCGHIDEventTap, down)
            _CG.CGEventPost(_kCGHIDEventTap, up)
        if down:
            _CG.CFRelease(down)
        if up:
            _CG.CFRelease(up)

    def _quartz_type(self, text: str) -> None:
        if _CG is None:
            return
        utf16 = text.encode("utf-16-le")
        units = [int.from_bytes(utf16[i:i + 2], "little") for i in range(0, len(utf16), 2)]
        for i in range(0, len(units), 20):
            chunk = units[i:i + 20]
            arr = (ctypes.c_uint16 * len(chunk))(*chunk)
            down = _CG.CGEventCreateKeyboardEvent(None, 0, True)
            up = _CG.CGEventCreateKeyboardEvent(None, 0, False)
            if down and up:
                _CG.CGEventKeyboardSetUnicodeString(down, len(chunk), arr)
                _CG.CGEventKeyboardSetUnicodeString(up, len(chunk), arr)
                _CG.CGEventPost(_kCGHIDEventTap, down)
                _CG.CGEventPost(_kCGHIDEventTap, up)
            if down:
                _CG.CFRelease(down)
            if up:
                _CG.CFRelease(up)

    def _run_hotkey(self, keys: list[str]) -> None:
        flags = 0
        main_key = ""
        mod_map = {
            "cmd": _kCGEventFlagMaskCommand,
            "command": _kCGEventFlagMaskCommand,
            "ctrl": _kCGEventFlagMaskControl,
            "control": _kCGEventFlagMaskControl,
            "alt": _kCGEventFlagMaskAlternate,
            "option": _kCGEventFlagMaskAlternate,
            "shift": _kCGEventFlagMaskShift,
        }
        for k in keys:
            low = k.lower().strip()
            if low in mod_map:
                flags |= mod_map[low]
            else:
                main_key = low

        code = _KEY_CODES.get(main_key)
        if code is not None:
            self._quartz_key(code, flags)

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
