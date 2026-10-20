# ESP32 Voice Assistant (experimental)

Local voice assistant on a Waveshare ESP32-S3-AUDIO-Board talking to a local LLM through Ollama. It first ran on a Mac (`qwen3:8b`, then `huihui_ai/qwen3-abliterated:14b`) and now runs on a Linux PC (`qwen3.5:27b`).
This is a trial run while we wait for a dedicated LLM server. What we learn here will shape the real setup.

## Part 1 – Voice weather query
Board (XiaoZhi firmware) → xiaozhi-esp32-server on the server machine (local STT → Ollama → local TTS) → board.
A `get_weather(location?)` tool uses Open-Meteo and defaults to **Nampa, ID** when you don't name a place.

## Setup on Linux (Ubuntu PC with Ollama)
Tested on Ubuntu 26.04 with an AMD Radeon AI PRO R9700 and Ollama running as a systemd service.

1. System packages, and USB access to the board (log out and back in after `usermod`):
   ```
   sudo apt install -y ffmpeg libopus0 curl git
   sudo usermod -aG dialout $USER
   ```
2. Pull the voice model: `ollama pull qwen3.5:27b`. Ollama can stay on 127.0.0.1; only the server talks to it.
3. Install xiaozhi-esp32-server into `~/projects/xiaozhi-esp32-server`, with a Python 3.10 env, CPU torch, Piper TTS
   and the SenseVoiceSmall and Piper voice models: `scripts/setup-server-linux.sh`
4. Install this repo's config, plugin and provider: `scripts/install-server.sh`.
   It detects the LAN IP and prints the board's OTA URL. Override with `LAN_IP=… MODEL=…`.
5. Start Piper and the server: `scripts/run-server.sh`
6. Test without the board: `~/projects/xiaozhi-esp32-server/main/xiaozhi-server/.venv/bin/python tools/ws_text_test.py "What's the weather?" ws://127.0.0.1:8000/xiaozhi/v1/`

## Setup on macOS
Homebrew `ffmpeg` and `opus`, Python 3.12 venv in the xiaozhi-esp32-server checkout at
`~/Documents/repos/xiaozhi-esp32-server`. Start Ollama on the LAN with `scripts/start-ollama.sh`, then steps 4–5 above.

## Board
- The board stores the server's OTA URL as an IP address: `http://<server-ip>:8003/xiaozhi/ota/`.
  Give the server a DHCP reservation (ours is **10.10.10.31**). After the server changes networks, re-run
  `scripts/install-server.sh` and set the new URL on the board.
- Wi-Fi is **2.4 GHz only**, and must be on the same LAN as the server. If the board can't join its saved
  network it opens a setup hotspot; join it and browse to 192.168.4.1 to set Wi-Fi and the OTA URL.
- Stock Waveshare firmware (XiaoZhi 2.5.0) wakes on **"ni hao xiao zhi"** (你好小智). The board detects it on-device
  and sends it as text; `server/config.yaml` lists it as a wake word so it doesn't reach the LLM, which would
  answer in Chinese. Changing the wake word needs a firmware rebuild (XiaoZhi "Custom Wake Word" option).

## Part 2 – Claude controls the local LLM
A small `local-llm` MCP server (`ask_local`, `list_models`) lets Claude Code hand off small tasks to Ollama.

## Plan
Full plan: [ESP32 Voice Assistant – Experimental Plan](https://docs.google.com/document/d/1LKtFHFKGZtDtuS5XtwG7OU1HQpyIoBrRifobBde8CZw/edit)

## License
Public domain ([The Unlicense](LICENSE)).
