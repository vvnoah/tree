#!/usr/bin/env bash
# One-time: give this laptop a private https address, so the fcad page (https) on the phone may talk to Fern.
#
# Why: Safari blocks an https page from calling a plain http address (http://10.22.16.20:8765).
# Tailscale puts the laptop and the phone in one private network (a "tailnet") and gives the laptop
# a name with a real certificate, like https://<laptop>.<tailnet>.ts.net. Only your own devices can reach it:
# we use "serve" (tailnet only), never "funnel" (that would be the whole internet).
#
# Usage: ./setup-tailscale.sh     (asks for your sudo password; prints a login link: open it, also fine on the phone)
set -e

sudo pacman -S --needed --noconfirm tailscale     # --needed: skip if it is already installed
sudo systemctl enable --now tailscaled            # the background service; --now = start it right away too

# --operator=$USER: from now on you (and Claude, as you) may run "tailscale serve" without sudo.
sudo tailscale up --operator="$USER"              # prints https://login.tailscale.com/... : open it and sign in

tailscale status | head -3                        # this laptop, now in the tailnet
echo
echo "Done here. On the iPhone: install the Tailscale app, sign in with the same account, switch it on."
