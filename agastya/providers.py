from __future__ import annotations

import asyncio
import json
import re
from typing import Any, Dict, List, Optional

import httpx

from .config import AgastyaConfig
from .models import ActionType, AgentAction, ScreenState

SYSTEM_PROMPT = """You are Agastya, an intelligent macOS desktop assistant.
You observe the user's current screen (screenshot + active app/window) and execute their goal step by step.

Respond with ONLY a single JSON object (no markdown fences, no extra prose) representing the NEXT atomic action:
{
  "type": "click" | "double_click" | "right_click" | "move" | "type" | "hotkey" | "scroll" | "open_app" | "wait" | "ask_user" | "done",
  "x": 0.5,
  "y": 0.5,
  "normalized": true,
  "text": "text to type, app name for open_app, or message for ask_user/done",
  "keys": ["cmd", "space"],
  "dx": 0,
  "dy": 0,
  "seconds": 0.5,
  "reason": "brief explanation of why this step is taken"
}

Rules:
- Coordinates x and y MUST be normalized floats between 0.0 and 1.0 (0.0,0.0 is top-left; 1.0,1.0 is bottom-right).
- Prefer "open_app" (e.g. text="Safari") or "hotkey" (e.g. ["cmd", "space"]) when launching apps instead of hunting for small Dock icons.
- Use "type" only after the target input field is focused.
- Use "ask_user" if the screen is ambiguous, requires login/credentials, or needs clarification.
- Use "done" as soon as the user's goal is visibly complete on screen.
"""


class ProviderError(RuntimeError):
    """Raised when an LLM provider request fails or returns an invalid response."""


def extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Parse a JSON object from raw model output, stripping markdown fences if present."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_match:
            text = brace_match.group(0)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProviderError(f"Model did not return valid JSON: {raw_text[:240]}") from exc
    if not isinstance(parsed, dict):
        raise ProviderError(f"Expected JSON object from model, got {type(parsed).__name__}")
    return parsed


def build_user_prompt(goal: str, screen: ScreenState, history: List[AgentAction]) -> str:
    hist_lines = []
    for idx, act in enumerate(history[-8:], start=1):
        hist_lines.append(f"{idx}. {act.type.value} ({act.reason or act.text or ''})")
    history_block = "\n".join(hist_lines) if hist_lines else "None yet."
    return (
        f"User Goal: {goal}\n"
        f"Active App: {screen.active_app or 'Unknown'}\n"
        f"Active Window: {screen.active_window or 'Unknown'}\n"
        f"Screen Resolution: {screen.width}x{screen.height}\n"
        f"Recent Actions:\n{history_block}\n\n"
        "Decide the single next action as JSON."
    )


class ModelClient:
    """Model-agnostic vision+text client supporting Gemini, OpenAI, Anthropic, and local Ollama/LM Studio."""

    def __init__(self, config: AgastyaConfig, timeout: float = 45.0) -> None:
        self.config = config
        self.timeout = timeout

    async def _post_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        json: Dict[str, Any],
        max_attempts: int = 4,
    ) -> Dict[str, Any]:
        last_err = ""
        for attempt in range(max_attempts):
            resp = await client.post(url, headers=headers, json=json)
            if resp.status_code < 400:
                return resp.json()
            last_err = f"API error {resp.status_code}: {resp.text[:300]}"
            if resp.status_code not in {429, 502, 503, 504} or attempt == max_attempts - 1:
                raise ProviderError(last_err)
            await asyncio.sleep(1.5 * (2 ** attempt))
        raise ProviderError(last_err)

    async def plan_next_action(
        self,
        goal: str,
        screen: ScreenState,
        history: List[AgentAction],
    ) -> AgentAction:
        provider = self.config.provider.lower()
        model = self.config.resolved_model()
        api_key = self.config.resolved_api_key()
        base_url = self.config.resolved_base_url()
        prompt = build_user_prompt(goal, screen, history)

        if provider == "gemini":
            raw = await self._call_gemini(model, api_key, base_url, prompt, screen)
        elif provider == "anthropic":
            raw = await self._call_anthropic(model, api_key, base_url, prompt, screen)
        else:
            raw = await self._call_openai_compatible(model, api_key, base_url, prompt, screen)

        data = extract_json_object(raw)
        return AgentAction.from_dict(data)

    async def _call_gemini(
        self,
        model: str,
        api_key: str,
        base_url: str,
        prompt: str,
        screen: ScreenState,
    ) -> str:
        if not api_key:
            raise ProviderError("Missing GEMINI_API_KEY (or GOOGLE_API_KEY) for Gemini provider.")
        url = f"{base_url}/models/{model}:generateContent?key={api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {
                            "inlineData": {
                                "mimeType": screen.mime_type,
                                "data": screen.image_base64,
                            }
                        },
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            body = await self._post_with_retry(client, url, json=payload)
        try:
            return body["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Unexpected Gemini response format: {body}") from exc

    async def _call_anthropic(
        self,
        model: str,
        api_key: str,
        base_url: str,
        prompt: str,
        screen: ScreenState,
    ) -> str:
        if not api_key:
            raise ProviderError("Missing ANTHROPIC_API_KEY for Anthropic provider.")
        url = f"{base_url}/messages"
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "max_tokens": 512,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": screen.mime_type,
                                "data": screen.image_base64,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            body = await self._post_with_retry(client, url, headers=headers, json=payload)
        try:
            return body["content"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Unexpected Anthropic response format: {body}") from exc

    async def _call_openai_compatible(
        self,
        model: str,
        api_key: str,
        base_url: str,
        prompt: str,
        screen: ScreenState,
    ) -> str:
        if not base_url:
            raise ProviderError(f"No base_url configured for provider '{self.config.provider}'.")
        if self.config.provider not in {"ollama", "lmstudio"} and not api_key:
            raise ProviderError(f"Missing API key for provider '{self.config.provider}'.")

        url = f"{base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload: Dict[str, Any] = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{screen.mime_type};base64,{screen.image_base64}",
                            },
                        },
                    ],
                },
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            body = await self._post_with_retry(client, url, headers=headers, json=payload)
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"Unexpected OpenAI-compatible response: {body}") from exc
