# ESP32 Voice Assistant (experimental)

Local voice assistant on a Waveshare ESP32-S3-AUDIO-Board talking to local LLMs. It first ran on a Mac (`qwen3:8b`, then `huihui_ai/qwen3-abliterated:14b`) and now runs on a Linux PC through the [local-llm-kit](https://github.com/alankelsey/local-llm-kit) router (`127.0.0.1:11440`), which sends each turn to a CPU model, the shared 27b on the GPUs, or OpenRouter.
This is a trial run while we wait for a dedicated LLM server. What we learn here will shape the real setup.

## Part 1 – Voice weather query
Board (XiaoZhi firmware) → xiaozhi-esp32-server on the server machine (local STT → router → local TTS) → board.
Weather is answered by tooling, not the LLM: a keyword intent (`server/providers/intent/keyword`) sends weather
questions straight to `get_weather` (Open-Meteo, defaults to **Nampa, ID**; now, tonight, tomorrow, a weekday, the weekend or the next few days), which speaks a fixed
sentence. Search-style questions ("who won…", "what time does … close", "latest news…") go to `web_answer`, which asks
the local-llm-kit router for a web-searched answer (OpenRouter web plugin, about $0.0014 each) and speaks it without
links. Everything else goes to the LLM, which gets no tools. Tests: `uv run --with pytest --with httpx pytest -q tests`.

## Setup on Linux (Ubuntu PC with Ollama)
Tested on Ubuntu 26.04 with an AMD Radeon AI PRO R9700 and Ollama running as a systemd service.

1. System packages, and USB access to the board (log out and back in after `usermod`):
   ```
   sudo apt install -y ffmpeg libopus0 curl git
   sudo usermod -aG dialout $USER
   ```
2. Start the local-llm-kit router and its CPU Ollama as user services (`machine/systemd/` in that repo).
   Everything except the voice server's ports 8000/8003 stays on 127.0.0.1. With ufw:
   `sudo ufw allow from 10.10.10.0/24 to any port 8000,8003 proto tcp`.
3. Install xiaozhi-esp32-server into `~/projects/xiaozhi-esp32-server`, with a Python 3.10 env, CPU torch, Piper TTS
   and the SenseVoiceSmall and Piper voice models: `scripts/setup-server-linux.sh`
4. Install this repo's config, plugin, provider and the `xiaozhi-voice` user service: `scripts/install-server.sh`.
   It uses this machine's hostname when the LAN router's DNS resolves it (else the LAN IP), prints the board's
   OTA URL, and enables the service. Override with `LAN_IP=…`.
5. Start it: `systemctl --user restart xiaozhi-voice` (logs: `journalctl --user -u xiaozhi-voice -f`).
   With linger on (`loginctl enable-linger $USER`) it starts at boot without a login.
   To run it in a terminal instead: `scripts/run-server.sh`.
6. Test without the board: `~/projects/xiaozhi-esp32-server/main/xiaozhi-server/.venv/bin/python tools/ws_text_test.py "What's the weather?" ws://127.0.0.1:8000/xiaozhi/v1/`

## Setup on macOS
Homebrew `ffmpeg` and `opus`, Python 3.12 venv in the xiaozhi-esp32-server checkout at
`~/Documents/repos/xiaozhi-esp32-server`. Start Ollama on the LAN with `scripts/start-ollama.sh`, then steps 4–5 above.

## Board
- The board stores the server's OTA URL in NVS (`wifi`/`ota_url`). Ours is `http://kunningAI:8003/xiaozhi/ota/`:
  the hostname, resolved by the LAN router's DNS, so a new DHCP address doesn't break it.
- Wi-Fi is **2.4 GHz only**, and must be on the same LAN as the server. If the board can't join its saved
  network it opens a setup hotspot; join it and browse to 192.168.4.1 to set Wi-Fi and the OTA URL.
- Firmware: XiaoZhi 2.5.2 built from `~/projects/xiaozhi-esp32` (ESP-IDF v6.1) with English UI and the custom wake
  word **"Hey Propagandhi"** (MultiNet7 English):
  `python scripts/build.py waveshare/esp32-s3-audio-board -c config.propagandhi.json --language en-US`, where
  `config.propagandhi.json` is the board's `config.json` plus `CONFIG_USE_AFE_WAKE_WORD=n`,
  `CONFIG_USE_CUSTOM_WAKE_WORD=y`, `CONFIG_CUSTOM_WAKE_WORD="hey propagandhi"`,
  `CONFIG_CUSTOM_WAKE_WORD_DISPLAY="Hey Propagandhi"`, `CONFIG_SR_MN_CN_NONE=y`, `CONFIG_SR_MN_EN_MULTINET7_QUANT=y`.
  Flash the app and assets only (bootloader, partition table, otadata, `xiaozhi.bin` at 0x20000, `generated_assets.bin`
  at 0x800000) so NVS (Wi-Fi, OTA URL) is kept. The board sends the wake word's display text; `server/config.yaml`
  lists it in `wakeup_words` so it doesn't reach the LLM.
- Stock Waveshare firmware (XiaoZhi 2.5.0) woke on "ni hao xiao zhi" (你好小智); a full-flash backup is kept outside the repo.

## Part 2 – Claude controls the local LLM
A small `local-llm` MCP server (`ask_local`, `list_models`) lets Claude Code hand off small tasks to Ollama.

## Plan
Full plan: [ESP32 Voice Assistant – Experimental Plan](https://docs.google.com/document/d/1LKtFHFKGZtDtuS5XtwG7OU1HQpyIoBrRifobBde8CZw/edit)

## License
Public domain ([The Unlicense](LICENSE)).
