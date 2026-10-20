#!/usr/bin/env bash
# Install our customizations into a xiaozhi-esp32-server checkout.
# Usage: [LAN_IP=x.x.x.x] [MODEL=name] scripts/install-server.sh [path/to/xiaozhi-esp32-server]
# Re-run after this machine changes networks: the board must be given the new address too.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$(uname)" = Darwin ]; then
  DEFAULT_XZ="$HOME/Documents/repos/xiaozhi-esp32-server"
  IP="${LAN_IP:-$(ipconfig getifaddr en0 || ipconfig getifaddr en1)}"
  MODEL="${MODEL:-huihui_ai/qwen3-abliterated:14b}"
else
  DEFAULT_XZ="$HOME/projects/xiaozhi-esp32-server"
  # The source address of the default route is the LAN address.
  IP="${LAN_IP:-$(ip -4 route get 1.1.1.1 | awk '{for (i = 1; i < NF; i++) if ($i == "src") print $(i + 1)}')}"
  MODEL="${MODEL:-qwen3.5:27b}"
fi
XZ="${1:-$DEFAULT_XZ}/main/xiaozhi-server"
[ -f "$XZ/app.py" ] || { echo "not a xiaozhi-server dir: $XZ" >&2; exit 1; }

# Plugin and provider are symlinked so edits in this repo take effect on restart.
ln -sfn "$REPO/server/plugins/get_weather_openmeteo.py" "$XZ/plugins_func/functions/get_weather_openmeteo.py"
ln -sfn "$REPO/server/providers/llm/openai_nothink" "$XZ/core/providers/llm/openai_nothink"

mkdir -p "$XZ/data"
sed -e "s/__LAN_IP__/$IP/g" -e "s|__MODEL__|$MODEL|g" "$REPO/server/config.yaml" > "$XZ/data/.config.yaml"
echo "Installed into $XZ (LAN IP $IP, model $MODEL)"
echo "Board OTA URL: http://$IP:8003/xiaozhi/ota/"
