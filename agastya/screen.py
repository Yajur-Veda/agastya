from __future__ import annotations

import base64
import io
import subprocess
import tempfile
from pathlib import Path
from typing import Tuple

from PIL import Image

from .models import ScreenState


def get_frontmost_app() -> Tuple[str, str]:
    """Return (app_name, window_title) of the frontmost macOS application."""
    script = (
        'tell application "System Events"\n'
        '  set frontApp to first application process whose frontmost is true\n'
        '  set appName to name of frontApp\n'
        '  set winTitle to ""\n'
        '  try\n'
        '    set winTitle to name of front window of frontApp\n'
        '  end try\n'
        '  return appName & "|||" & winTitle\n'
        'end tell'
    )
    try:
        out = subprocess.check_output(
            ["osascript", "-e", script],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        ).strip()
        if "|||" in out:
            app, win = out.split("|||", 1)
            return app.strip(), win.strip()
        return out, ""
    except Exception:
        return "", ""


def capture_screen(max_width: int = 1280, quality: int = 65) -> ScreenState:
    """Capture the main display on macOS using screencapture and return a compressed ScreenState."""
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(
            ["screencapture", "-x", "-C", "-t", "jpg", str(tmp_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        with Image.open(tmp_path) as img:
            orig_w, orig_h = img.size
            if orig_w > max_width:
                ratio = max_width / float(orig_w)
                rgb = img.convert("RGB").resize((max_width, int(orig_h * ratio)), Image.Resampling.BILINEAR)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=quality)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            else:
                b64 = base64.b64encode(tmp_path.read_bytes()).decode("ascii")
    finally:
        tmp_path.unlink(missing_ok=True)

    app_name, win_title = get_frontmost_app()
    return ScreenState(
        image_base64=b64,
        width=orig_w,
        height=orig_h,
        active_app=app_name,
        active_window=win_title,
        mime_type="image/jpeg",
    )
