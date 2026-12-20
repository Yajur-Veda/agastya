<div align="center">

<img src="docs/og.jpg" alt="Agastya — Open-source hands-free AI agent for macOS" width="100%" style="border-radius:12px;" />

# Agastya (अगस्त्य)

**Open-source, hands-free voice & screen AI agent for macOS.**  
*Holographic Floating AI Orb · Zero-Subprocess CoreGraphics · Multi-Action Batching · Cloud or 100% Local Ollama*

[![Website](https://img.shields.io/badge/Website-yajur--veda.github.io%2Fagastya-0ea5e9.svg)](https://yajur-veda.github.io/agastya/)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)
[![macOS 14+](https://img.shields.io/badge/macOS-14%2B%20Apple%20Silicon-black.svg)](#quick-start)
[![Swift 6](https://img.shields.io/badge/Swift-6-F05138.svg)](#architecture)
[![GitHub Stars](https://img.shields.io/github/stars/Yajur-Veda/agastya?style=social)](https://github.com/Yajur-Veda/agastya/stargazers)

</div>

---

**One-line install (macOS 14+ Apple Silicon):**

```bash
curl -fsSL https://yajur-veda.github.io/agastya/install.sh | sh
```

**Agastya** (*named after Rishi Agastya*, built under [**Yajur-Veda**](https://github.com/Yajur-Veda)) is a free, MIT-licensed, model-agnostic alternative to **OpenAI Skydive** and **FreeFall**. It floats as a translucent **60fps holographic plasma sphere** over your desktop, listens hands-free via Apple Speech Recognition, sees your screen, and drives any Mac app with sub-millisecond native `CGEvent` execution.

## Why Agastya?

| Feature | OpenAI Skydive | FreeFall | **Agastya (अगस्त्य)** |
| :--- | :---: | :---: | :---: |
| **Open Source (MIT)** | ❌ ($100+/mo) | ✅ | ✅ |
| **Bring Any Model** (Gemini, Claude, GPT, DeepSeek, OpenRouter) | ❌ | ✅ | ✅ |
| **100% Offline Local Mode** (Ollama / LM Studio) | ❌ | ✅ | ✅ |
| **Transparent Holographic Orb UI** (60fps `Canvas`, free drag) | HUD | Menu Bar | ✅ |
| **Hands-Free Voice Auto-Run** (`⌥Space` + silence commit) | ✅ | Push-to-talk | ✅ |
| **Multi-Action Batching** (up to 4 steps per VLM turn) | ✅ | Streaming | ✅ |
| **Zero-Subprocess `CGEvent` Mouse & Keyboard** | Native | Native | ✅ |
| **Safety Gate + `Esc × 2` Kill Switch** | ✅ | ✅ | ✅ |

## Measured Latency Benchmarks (Apple Silicon, macOS)

| Stage | Before (Subprocess) | After (Native) | Speedup |
| :--- | :---: | :---: | :---: |
| Mouse move (`CGEvent` warm) | `~1,800 ms` (`swift -e`) | **`0.009 ms`** (`ctypes` `CGEvent`) | **~200,000×** |
| Keyboard / Hotkey (`TYPE` / `HOTKEY`) | `165.6 ms` (`osascript`) | **`< 2 ms`** (`CGEvent` Unicode) | **~80×** |
| Screen Capture (`960px / q55`) | `402 ms` (`95.8 KB`) | **`365 ms`** (`38.3 KB`, 2.5× smaller) | **2.5× payload** |
| Planning (`gemini-3.5-flash-lite`) | Single action/turn | **`1.55 s`** (up to 4 batched actions) | **3–4× fewer turns** |

## Architecture

```mermaid
flowchart LR
    U["Voice (SFSpeechRecognizer) / Text"] --> HUD["60fps Holographic Orb (Agastya.app)"]
    HUD <-->|"Local WebSocket ws://127.0.0.1:8765"| B["Python Brain (AgastyaAgent)"]
    B -->|"Persistent HTTP Pool + Action Batching"| VLM["Gemini / Claude / OpenAI / Ollama"]
    B -->|"Safety Gate"| SG["Confirmation Prompt"]
    HUD -->|"CGEvent / CGDisplayCreateImage"| OS["macOS Desktop & Apps"]
```

## Quick Start

```bash
git clone https://github.com/shubhransh-gupta/agastya.git
cd agastya

# 1. Try offline demo immediately (zero API key, zero permissions)
make setup
make demo

# 2. Build Python brain + self-starting Agastya.app in one command
make app
open build/Agastya.app

# 3. Configure your model (Gemini, OpenAI, Anthropic, or 100% local Ollama)
uv run agastya config --provider gemini --api-key "YOUR_API_KEY"
# Or 100% offline with Ollama:
# uv run agastya config --provider ollama --model qwen2.5vl:7b

# 4. Check permissions, readiness.json, and live model ping
uv run agastya doctor --ping
cat ~/Library/Application\ Support/Agastya/readiness.json

# 5. Launch the floating holographic AI orb (auto-starts the local brain)
open build/Agastya.app
```

### Package & Benchmark

```bash
make dmg          # builds dist/Agastya-macOS.dmg + dist/SHA256SUMS
make bench-speed  # runs offline latency benchmark -> BENCHMARKS.md
```

- **Click the orb** (or press **`Option + Space`** anywhere) to speak hands-free — auto-submits when you pause.
- **Drag the orb** anywhere on your screen; it floats transparently over all Spaces.
- **Right-click the orb** to switch modes (`Drive` / `Guide` / `Dry-Run`) or models.
- **Press `Esc` twice** anywhere to immediately halt execution.

## Standalone CLI Mode

```bash
# Safe Dry-Run (default)
uv run agastya run "Open Google Chrome and search for AI news"

# Live Drive Mode
uv run agastya run --live "Open Chrome, go to linkedin.com, and scroll down"
```

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Yajur-Veda/agastya&type=Date)](https://star-history.com/#Yajur-Veda/agastya&Date)

## Contributing

Contributions, issues, and feature requests are welcome! See [LICENSE](LICENSE) (MIT).
