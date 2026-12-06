#!/usr/bin/env bash
# serve.sh — run a model you have in Ollama directly in llama.cpp, set up for agents like Hermes.
#   ./serve.sh                     qwen2.5-coder:7b
#   ./serve.sh qwen3:4b            any model from `ollama list`
# Then Hermes talks to http://127.0.0.1:8080/v1 as model "local" (see ../hermestest/use-backend.sh)
set -euo pipefail
# Reuse the model Ollama already downloaded: its GGUF file is the "FROM" line of the modelfile.
MODEL=${1:-qwen2.5-coder:7b}
GGUF=$(ollama show --modelfile "$MODEL" | awk '/^FROM /{print $2}')
# free the graphics card: unload whatever Ollama has loaded (only one model fits in 6 GB)
for m in $(ollama ps | awk 'NR>1{print $1}'); do ollama stop "$m"; done
exec llama-server -m "$GGUF" --alias local \
  --host 127.0.0.1 --port 8080 \
  --jinja \
  -c 65536 \
  -fa on -ctk q8_0 -ctv q8_0
# --jinja        use the model's own chat template: tool calls become real tool calls (not text)
# -c 65536       64k context, the minimum Hermes accepts
# -fa on + -ctk/-ctv q8_0   flash attention and a compressed KV cache: ~half the memory for that context
# (no -ngl): llama.cpp itself fits as many layers on the 6 GB card as it can; the rest runs from RAM
