#!/usr/bin/env bash
# serve-qwen.sh — run qwen2.5-coder:7b in llama.cpp, set up for agents like Hermes.
#   ./serve-qwen.sh            then Hermes talks to http://127.0.0.1:8080/v1 (see ../hermestest/use-backend.sh)
set -euo pipefail
# Reuse the model Ollama already downloaded: its GGUF file is the "FROM" line of the modelfile.
GGUF=$(ollama show --modelfile qwen2.5-coder:7b | awk '/^FROM /{print $2}')
ollama stop qwen-hermes 2>/dev/null || true          # free the graphics card: only one model fits in 6 GB
ollama stop qwen2.5-coder:7b 2>/dev/null || true
exec llama-server -m "$GGUF" --alias qwen \
  --host 127.0.0.1 --port 8080 \
  --jinja \
  -c 65536 \
  -fa on -ctk q8_0 -ctv q8_0 \
  -ngl 99
# --jinja        use the model's own chat template: tool calls become real tool calls (not text)
# -c 65536       64k context, the minimum Hermes accepts
# -fa on + -ctk/-ctv q8_0   flash attention and a compressed KV cache: ~half the memory for that context
# -ngl 99        put all layers on the graphics card; if it doesn't fit, lower it (e.g. 24) and the rest uses RAM
