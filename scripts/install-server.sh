#!/usr/bin/env bash
# Install our customizations into a xiaozhi-esp32-server checkout.
# Usage: [LAN_IP=address] scripts/install-server.sh [path/to/xiaozhi-esp32-server]
# Re-run after this machine changes networks: the board must be given the new address too.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$(uname)" = Darwin ]; then
  DEFAULT_XZ="$HOME/Documents/repos/xiaozhi-esp32-server"
  IP="${LAN_IP:-$(ipconfig getifaddr en0 || ipconfig getifaddr en1)}"
else
  DEFAULT_XZ="$HOME/projects/xiaozhi-esp32-server"
  # The LAN router's DNS resolves this machine's hostname, so the board keeps working when DHCP
  # hands out a new address. Falls back to the default route's source address.
  GW="$(ip -4 route show default | awk '{print $3; exit}')"
  if command -v dig >/dev/null && dig +short +time=2 @"$GW" "$(hostname)" | grep -q '^[0-9]'; then
    IP="${LAN_IP:-$(hostname)}"
  else
    IP="${LAN_IP:-$(ip -4 route get 1.1.1.1 | awk '{for (i = 1; i < NF; i++) if ($i == "src") print $(i + 1)}')}"
  fi
fi
XZ="${1:-$DEFAULT_XZ}/main/xiaozhi-server"
[ -f "$XZ/app.py" ] || { echo "not a xiaozhi-server dir: $XZ" >&2; exit 1; }

# Plugin and provider are symlinked so edits in this repo take effect on restart.
ln -sfn "$REPO/server/plugins/get_weather_openmeteo.py" "$XZ/plugins_func/functions/get_weather_openmeteo.py"
ln -sfn "$REPO/server/plugins/announce.py" "$XZ/plugins_func/functions/announce.py"
ln -sfn "$REPO/server/plugins/web_answer.py" "$XZ/plugins_func/functions/web_answer.py"
ln -sfn "$REPO/server/providers/llm/openai_nothink" "$XZ/core/providers/llm/openai_nothink"
ln -sfn "$REPO/server/home-prompt.txt" "$XZ/home-prompt.txt"
ln -sfn "$REPO/server/providers/intent/keyword" "$XZ/core/providers/intent/keyword"
ln -sfn "$REPO/server/providers/memory/mem_local_en" "$XZ/core/providers/memory/mem_local_en"

mkdir -p "$XZ/data"
sed -e "s/__LAN_IP__/$IP/g" "$REPO/server/config.yaml" > "$XZ/data/.config.yaml"
echo "Installed into $XZ (server address $IP)"

# Start the voice server at boot (user service; linger keeps it running without a login).
if [ "$(uname)" != Darwin ]; then
  mkdir -p "$HOME/.config/systemd/user"
  ln -sfn "$REPO/systemd/xiaozhi-voice.service" "$HOME/.config/systemd/user/xiaozhi-voice.service"
  systemctl --user daemon-reload
  systemctl --user enable xiaozhi-voice.service
  echo "Enabled xiaozhi-voice (start now: systemctl --user restart xiaozhi-voice; logs: journalctl --user -u xiaozhi-voice -f)"
fi
echo "Board OTA URL: http://$IP:8003/xiaozhi/ota/"
