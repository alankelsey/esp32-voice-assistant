#!/usr/bin/env bash
# One-time setup of xiaozhi-esp32-server on Ubuntu: server code, Python env, STT and TTS models.
# Safe to re-run; finished steps are skipped. Needs ffmpeg and libopus0 from apt first.
# Usage: scripts/setup-server-linux.sh [path/to/xiaozhi-esp32-server]
set -euo pipefail
ROOT="${1:-$HOME/projects/xiaozhi-esp32-server}"
XZ="$ROOT/main/xiaozhi-server"
export PATH="$HOME/.local/bin:$PATH"

for cmd in ffmpeg curl; do
  command -v "$cmd" >/dev/null || { echo "$cmd is required: sudo apt install -y ffmpeg curl" >&2; exit 1; }
done
compgen -G "/usr/lib/*/libopus.so.0" >/dev/null || { echo "libopus is required: sudo apt install -y libopus0" >&2; exit 1; }

# uv provides Python 3.10, which upstream requires (torch 2.2.2 has no wheels for newer Pythons).
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh

if [ ! -f "$XZ/app.py" ]; then
  mkdir -p "$ROOT"
  curl -sL https://codeload.github.com/xinnan-tech/xiaozhi-esp32-server/tar.gz/HEAD | tar xz --strip-components=1 -C "$ROOT"
fi
cd "$XZ"

if [ ! -x .venv/bin/python ]; then
  uv venv -q -p 3.10 .venv
fi
# CPU torch: STT and VAD are light, and it keeps the GPU free for Ollama.
TORCH=(--index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cpu
       "torch==2.2.2+cpu" "torchaudio==2.2.2+cpu")
uv pip install -p .venv/bin/python -q "${TORCH[@]}" -r requirements.txt "piper-tts[http]" certifi

# SenseVoiceSmall weights are not in the upstream repo.
[ -s models/SenseVoiceSmall/model.pt ] ||
  curl -fL -o models/SenseVoiceSmall/model.pt https://huggingface.co/FunAudioLLM/SenseVoiceSmall/resolve/main/model.pt

mkdir -p data/piper tmp
for f in en_US-lessac-medium.onnx en_US-lessac-medium.onnx.json; do
  [ -s "data/piper/$f" ] ||
    curl -fL -o "data/piper/$f" "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/$f"
done

.venv/bin/python -c "import torch, funasr, opuslib_next, piper, flask" && echo "Setup done in $XZ"
echo "Next: scripts/install-server.sh, then scripts/run-server.sh"
