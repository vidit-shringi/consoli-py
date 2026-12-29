#!/bin/bash
xset s off
xset -dpms
openbox &
export PATH="/usr/games:$PATH"
(bash /opt/visute/install-games.sh --verify >"$HOME/.config/visute/verification.txt" 2>&1) &
exec dbus-run-session -- python3 /opt/visute/console.py
