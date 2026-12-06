#!/usr/bin/env bash
# setup-talk.sh — give Fern a voice: a small chat model that runs on this laptop, offline.
#
# What it does, step by step:
#   1. installs Ollama (the program that runs local models) in ~/.local — no sudo needed
#   2. runs it as a user service, so it starts by itself after a reboot
#   3. downloads one small model once (the only time anything is fetched)
# After that Fern talks without internet. Run again any time: it skips what is already done.
set -euo pipefail                         # stop at the first error, treat unset variables as errors

MODEL=${1:-gemma3:4b}                     # ~3.3 GB, good at Dutch, fits the RTX 3060's 6 GB
OPT=~/.local/opt/ollama                   # where the program files go
BIN=~/.local/bin                          # already on PATH (claude and codex live here too)

# 1. Install: the official Linux build is one archive with the program and its GPU libraries.
if [ ! -x "$OPT/bin/ollama" ]; then
  mkdir -p "$OPT" "$BIN"
  url=https://github.com/ollama/ollama/releases/latest/download/ollama-linux-amd64.tar.zst
  echo "downloading Ollama…"
  curl -fL --progress-bar "$url" | zstd -d | tar -x -C "$OPT"   # download → unpack zstd → untar, no temp file
fi
ln -sf "$OPT/bin/ollama" "$BIN/ollama"    # so "ollama" works as a command

# 2. A systemd *user* service: runs as you, starts at login, no root.
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/ollama.service <<EOF
[Unit]
Description=Ollama (local models for Fern)

[Service]
ExecStart=$OPT/bin/ollama serve
Environment=OLLAMA_HOST=127.0.0.1:11434
Restart=on-failure

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now ollama      # start now and at every login

# wait until it answers (a few seconds the first time)
for _ in $(seq 30); do curl -s 127.0.0.1:11434 >/dev/null && break; sleep 1; done

# 3. The model: fetched once, then it lives in ~/.ollama/models.
ollama pull "$MODEL"
echo "ready: $(ollama list | grep "${MODEL%%:*}")"
