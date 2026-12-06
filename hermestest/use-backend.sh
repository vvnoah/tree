#!/usr/bin/env bash
# use-backend.sh ollama|llamacpp — point Hermes at Ollama (port 11434) or llama-server (port 8080).
set -euo pipefail
case "${1:-}" in
  ollama)   url=http://127.0.0.1:11434/v1; model=qwen-hermes ;;
  llamacpp) url=http://127.0.0.1:8080/v1;  model=local ;;       # llama-server --alias local
  *) echo "use: $0 ollama|llamacpp"; exit 1 ;;
esac
~/.local/bin/hermes config set model.base_url "$url"
~/.local/bin/hermes config set model.default "$model"
echo "Hermes → $url ($model).  Test:  HERMES_MODEL=$model ../.venv/bin/python run.py"
