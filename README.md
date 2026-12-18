# Agastya (अगस्त्य)

**Agastya** (*"Take Flight"*) is a free, MIT-licensed, model-agnostic voice & screen-controlled macOS AI assistant — an open-source alternative to OpenAI Skydive and a clean implementation of FreeFall's architecture.

## Architecture

Agastya splits responsibilities between a **native Swift macOS menu bar app** and a **model-agnostic Python brain**, communicating over a local WebSocket (`ws://127.0.0.1:8765`):

- **Native macOS App (`macos/Sources/AgastyaApp`)**:
  - Menu bar status item + SwiftUI HUD popover
  - Voice input via Apple `SFSpeechRecognizer` + `AVAudioEngine`
  - Screen capture + frontmost app detection
  - OS input execution via `CGEvent` (clicks, double-clicks, right-clicks, typing, hotkeys, scrolling)
  - Visual **Guide** target ring overlay
  - Global `Esc × 2` kill switch to halt execution immediately
- **Python Brain (`agastya/`)**:
  - **Model-Agnostic Vision+Language Client**: Gemini, OpenAI, Anthropic Claude, OpenRouter, DeepSeek, or fully local models via **Ollama** / **LM Studio**
  - **Operating Modes**: `Dry-Run` (simulate safely), `Guide` (highlight targets without clicking), `Drive` (active OS control)
  - **Safety Gate**: Requires explicit user confirmation for destructive shell commands, financial/checkout actions, deletions, or external sends
  - **Standalone CLI**: Run tasks directly from terminal (`agastya run "..."`) without launching the GUI

## Quick Start

```bash
# 1. Install Python dependencies
make setup

# 2. Check macOS permissions & provider config
uv run agastya doctor

# 3. Try a safe Dry-Run from the terminal
export GEMINI_API_KEY="your-key"   # or OPENAI_API_KEY / ANTHROPIC_API_KEY / Ollama
uv run agastya run "Open Safari and search for weather in Bengaluru"

# 4. Run live (Drive mode)
uv run agastya run --live "Open Calculator"
```

## Running the Native Menu Bar App (`Agastya.app`)

```bash
# Build Agastya.app
make app

# Terminal 1: Start the Python Brain WebSocket server
make serve

# Terminal 2: Launch the macOS Menu Bar App
open build/Agastya.app
```

> **macOS Permissions**: Grant **Accessibility** and **Screen Recording** permissions in *System Settings → Privacy & Security* for `Agastya` (and your terminal if using CLI `--live` mode).

## Switching Models / Running Locally

```bash
# Use local Ollama vision model (100% offline)
uv run agastya config --provider ollama --model qwen2.5vl:7b

# Use Anthropic Claude
uv run agastya config --provider anthropic --model claude-sonnet-4-20250514

# Use Google Gemini
uv run agastya config --provider gemini --model gemini-3.5-flash-lite
```
