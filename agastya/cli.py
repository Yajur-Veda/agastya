from __future__ import annotations

import argparse
import asyncio
import shutil
import subprocess
import sys
from typing import Optional

from .agent import AgastyaAgent
from .config import PROVIDER_DEFAULTS, AgastyaConfig
from .executor import LocalMacExecutor
from .models import AgentAction, ExecutionMode, SafetyAssessment
from .screen import capture_screen
from .server import serve_ws


def _run_doctor(config: AgastyaConfig) -> int:
    print("Agastya System Check")
    print("------------------")
    print(f"Provider       : {config.provider}")
    print(f"Model          : {config.resolved_model()}")
    print(f"Base URL       : {config.resolved_base_url()}")
    has_key = bool(config.resolved_api_key()) or config.provider in {"ollama", "lmstudio"}
    print(f"Auth Ready     : {'yes' if has_key else 'NO (set API key or use ollama)'}")
    print(f"screencapture  : {'found' if shutil.which('screencapture') else 'missing'}")
    print(f"swift          : {'found' if shutil.which('swift') else 'missing'}")

    ax_check = subprocess.run(
        [
            "swift",
            "-e",
            "import ApplicationServices; print(AXIsProcessTrusted())",
        ],
        capture_output=True,
        text=True,
    )
    ax_trusted = ax_check.stdout.strip() == "true"
    print(f"Accessibility  : {'trusted' if ax_trusted else 'not trusted (grant in System Settings > Privacy & Security)'}")
    return 0


async def _run_cli_task(
    config: AgastyaConfig,
    goal: str,
    mode: ExecutionMode,
) -> int:
    agent = AgastyaAgent(config)
    executor = LocalMacExecutor()

    async def capture_fn():
        state = capture_screen()
        executor.screen_width = state.width
        executor.screen_height = state.height
        return state

    async def execute_fn(action: AgentAction, exec_mode: ExecutionMode) -> str:
        return await executor.execute(action, exec_mode)

    async def confirm_fn(action: AgentAction, safety: SafetyAssessment) -> bool:
        print(f"\n[SAFETY GATE - {safety.risk_level.upper()}] {safety.reason}")
        print(f"Action: {action.type.value} | text={action.text} | keys={action.keys}")
        ans = input("Allow this action? [y/N]: ").strip().lower()
        return ans in {"y", "yes"}

    async def on_step(step: int, action: AgentAction, outcome: str) -> None:
        print(f"[Step {step}] {action.type.value} -> {outcome}")
        if action.reason:
            print(f"         reason: {action.reason}")

    print(f"Agastya ({mode.value}) | provider={config.provider} | model={config.resolved_model()}")
    print(f"Goal: {goal}\n")
    await agent.run(
        goal=goal,
        mode=mode,
        capture_fn=capture_fn,
        execute_fn=execute_fn,
        confirm_fn=confirm_fn,
        on_step=on_step,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agastya",
        description="Agastya — Open-source voice & screen AI agent for macOS",
    )
    sub = parser.add_subparsers(dest="command")

    run_p = sub.add_parser("run", help="Run a single goal from the terminal")
    run_p.add_argument("goal", help="Natural-language instruction for Agastya")
    run_p.add_argument("--live", action="store_true", help="Execute real clicks/typing (Drive mode)")
    run_p.add_argument("--guide", action="store_true", help="Show target coordinates without clicking")
    run_p.add_argument("--provider", choices=sorted(PROVIDER_DEFAULTS.keys()), help="Override AI provider")
    run_p.add_argument("--model", help="Override AI model name")

    serve_p = sub.add_parser("serve", help="Start the local WebSocket brain for Agastya.app")
    serve_p.add_argument("--host", help="Bind host (default 127.0.0.1)")
    serve_p.add_argument("--port", type=int, help="Bind port (default 8765)")
    serve_p.add_argument("--provider", choices=sorted(PROVIDER_DEFAULTS.keys()), help="Override AI provider")
    serve_p.add_argument("--model", help="Override AI model name")

    cfg_p = sub.add_parser("config", help="View or update ~/.agastya/config.json")
    cfg_p.add_argument("--provider", choices=sorted(PROVIDER_DEFAULTS.keys()))
    cfg_p.add_argument("--model")
    cfg_p.add_argument("--api-key")
    cfg_p.add_argument("--base-url")

    sub.add_parser("doctor", help="Check macOS permissions, tools, and model configuration")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = AgastyaConfig.load()

    if args.command == "doctor":
        return _run_doctor(config)

    if args.command == "config":
        changed = False
        if args.provider:
            config.provider = args.provider
            changed = True
        if args.model is not None:
            config.model = args.model
            changed = True
        if args.api_key is not None:
            config.api_key = args.api_key
            changed = True
        if args.base_url is not None:
            config.base_url = args.base_url
            changed = True
        if changed:
            path = config.save()
            print(f"Saved config to {path}")
        else:
            print(f"provider={config.provider} model={config.resolved_model()} base_url={config.resolved_base_url()}")
        return 0

    if args.command == "serve":
        if args.provider:
            config.provider = args.provider
        if args.model:
            config.model = args.model
        if args.host:
            config.ws_host = args.host
        if args.port:
            config.ws_port = args.port
        try:
            asyncio.run(serve_ws(config))
        except KeyboardInterrupt:
            pass
        return 0

    if args.command == "run":
        if args.provider:
            config.provider = args.provider
        if args.model:
            config.model = args.model
        mode = ExecutionMode.DRY_RUN
        if args.live:
            mode = ExecutionMode.DRIVE
        elif args.guide:
            mode = ExecutionMode.GUIDE
        return asyncio.run(_run_cli_task(config, args.goal, mode))

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
