#!/bin/bash
xset s off
xset -dpms
openbox &
exec dbus-run-session -- python3 /opt/visute/console.py
