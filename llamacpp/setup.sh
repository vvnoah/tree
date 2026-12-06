#!/usr/bin/env bash
# setup.sh — install llama.cpp (the engine under Ollama) in ~/.local, to run it directly.
# Why directly: --jinja for real tool calls, and a compressed KV cache so 64k context fits better on 6 GB.
# The official CUDA build from GitHub, for the RTX 3060. No sudo. Run again to update.
set -euo pipefail
TAG=${1:-$(gh release list -R ggml-org/llama.cpp -L 1 --json tagName -q '.[0].tagName')}   # newest build, e.g. b13030
OPT=~/.local/opt/llama.cpp/$TAG
if [ ! -x "$OPT/llama-server" ]; then
  mkdir -p "$OPT" && cd "$OPT"
  # the program (~230 MB) and NVIDIA's CUDA runtime it needs (~440 MB), straight from the GitHub release
  gh release download "$TAG" -R ggml-org/llama.cpp -p "llama-$TAG-bin-ubuntu-cuda-13.5-x64.tar.gz" -p "cudart-llama-$TAG-bin-ubuntu-cuda-13.5-x64.tar.gz"
  for f in *.tar.gz; do tar -xzf "$f" --strip-components=1 && rm "$f"; done   # unpack into this folder
fi
mkdir -p ~/.local/bin && ln -sf "$OPT/llama-server" ~/.local/bin/llama-server
llama-server --version 2>&1 | tail -2
