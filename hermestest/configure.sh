#!/usr/bin/env bash
# configure.sh — after installing Hermes: point it at the local Ollama only, and keep it careful.
set -euo pipefail
H=~/.local/bin/hermes
$H config set model.provider custom                       # "custom" = an OpenAI-style address we give it
$H config set model.base_url http://127.0.0.1:11434/v1    # Ollama on this laptop: nothing goes to the cloud
$H config set model.default qwen-hermes                   # qwen2.5-coder:7b with 64k context (see Modelfile)
$H config set approvals.mode manual                       # always ask before running a command (never "off"/--yolo)
$H config set telemetry.shared_metrics.enabled false     # off by default; set explicitly anyway
$H config set telemetry.shared_metrics.send false
echo "Hermes now uses:"; grep -A3 '^model:' ~/.hermes/config.yaml
