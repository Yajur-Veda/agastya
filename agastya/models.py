from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ExecutionMode(str, Enum):
    """Operating modes for Agastya, matching FreeFall's safety-first workflow."""

    DRY_RUN = "dry_run"       # Plan & log actions without touching mouse/keyboard
    GUIDE = "guide"           # Highlight target coordinates visually without clicking
    DRIVE = "drive"           # Active OS control (clicks, typing, scrolling)
    BACKGROUND = "background" # App-targeted actions without hijacking cursor where possible


class ActionType(str, Enum):
    """Supported desktop automation actions."""

    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    MOVE = "move"
    TYPE = "type"
    HOTKEY = "hotkey"
    SCROLL = "scroll"
    OPEN_APP = "open_app"
    WAIT = "wait"
    ASK_USER = "ask_user"
    DONE = "done"


@dataclass
class AgentAction:
    """Single atomic desktop action produced by the planner."""

    type: ActionType
    x: Optional[float] = None          # Normalized [0..1] or screen pixel X
    y: Optional[float] = None          # Normalized [0..1] or screen pixel Y
    text: Optional[str] = None         # Text to type, app name, or message
    keys: List[str] = field(default_factory=list)  # Hotkey combo, e.g. ["cmd", "space"]
    dx: float = 0.0                    # Horizontal scroll delta
    dy: float = 0.0                    # Vertical scroll delta
    seconds: float = 0.5               # Wait duration
    reason: str = ""                   # Human-readable rationale for HUD/logs
    normalized: bool = True            # Whether x/y are normalized [0.0..1.0]
    submit: bool = False               # Whether to press Return after typing

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "x": self.x,
            "y": self.y,
            "text": self.text,
            "keys": self.keys,
            "dx": self.dx,
            "dy": self.dy,
            "seconds": self.seconds,
            "reason": self.reason,
            "normalized": self.normalized,
            "submit": self.submit,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentAction":
        raw_type = str(data.get("type", "wait")).lower()
        try:
            action_type = ActionType(raw_type)
        except ValueError:
            action_type = ActionType.WAIT
        return cls(
            type=action_type,
            x=data.get("x"),
            y=data.get("y"),
            text=data.get("text"),
            keys=list(data.get("keys") or []),
            dx=float(data.get("dx") or 0.0),
            dy=float(data.get("dy") or 0.0),
            seconds=float(data.get("seconds") or 0.5),
            reason=str(data.get("reason") or ""),
            normalized=bool(data.get("normalized", True)),
            submit=bool(data.get("submit", False)),
        )


@dataclass
class ScreenState:
    """Captured screen context sent from the macOS companion or CLI capturer."""

    image_base64: str
    width: int
    height: int
    active_app: str = ""
    active_window: str = ""
    mime_type: str = "image/jpeg"


@dataclass
class SafetyAssessment:
    """Result of evaluating an action against safety guardrails."""

    requires_confirmation: bool
    risk_level: str  # "low" | "medium" | "high"
    reason: str = ""
