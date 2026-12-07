#!/usr/bin/env bash
# Let Fern (fern_web.py) start by itself, like Ollama already does.
# Usage: ./fern-autostart.sh        → install + start
#        ./fern-autostart.sh off    → stop and remove
#
# How: a systemd *user* service. systemd is the program that starts everything on Linux;
# a "user" service runs as you (no sudo) and starts when you log in.
# Check it with:  systemctl --user status fern-web     Log:  journalctl --user -u fern-web
set -e
cd "$(dirname "$0")"
unit=~/.config/systemd/user/fern-web.service

if [ "$1" = off ]; then
  systemctl --user disable --now fern-web     # --now = also stop it right away
  rm -f "$unit"
  systemctl --user daemon-reload               # tell systemd the file is gone
  exit 0
fi

./fern-web.sh stop                             # a hand-started Fern would hold port 8765

# The unit file: what to run, where, and when. %h = your home folder.
mkdir -p "$(dirname "$unit")"
cat > "$unit" <<'EOF'
[Unit]
Description=Fern for the phone (fern_web.py, port 8765)
After=ollama.service
Wants=ollama.service

[Service]
WorkingDirectory=%h/dev/tree
ExecStart=%h/dev/tree/.venv/bin/python fern_web.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload                 # read the new file
systemctl --user enable --now fern-web         # enable = start at every login; --now = start it now too
sleep 10                                       # Fern loads its model first
systemctl --user is-active fern-web
