#!/usr/bin/env sh
set -eu

REPO_URL="${AGASTYA_REPO_URL:-https://github.com/Yajur-Veda/agastya.git}"
INSTALL_DIR="${AGASTYA_DIR:-$HOME/agastya}"

echo "🧘🏽‍♂️ Installing Agastya (अगस्त्य)..."

if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is required." >&2
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

if [ -d "$INSTALL_DIR/.git" ]; then
  echo "Updating existing checkout in $INSTALL_DIR..."
  git -C "$INSTALL_DIR" pull --ff-only
else
  git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
fi

cd "$INSTALL_DIR"
make setup

if [ "$(uname -s)" = "Darwin" ] && command -v swift >/dev/null 2>&1; then
  echo "Building native macOS floating orb (Agastya.app)..."
  make app
fi

cat <<EOF

✅ Agastya installed at: $INSTALL_DIR

Next steps:
  1. Configure a model (or use local Ollama):
     cd "$INSTALL_DIR"
     uv run agastya config --provider gemini --api-key "YOUR_KEY"
     # or offline: uv run agastya config --provider ollama --model qwen2.5vl:7b

  2. Check macOS permissions:
     uv run agastya doctor

  3. Start the brain & launch the floating AI orb:
     make serve &
     open build/Agastya.app
EOF
