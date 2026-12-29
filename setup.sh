#!/bin/bash
set -e
cd /opt/visute
printf '\033[2J\033[H\033[96m◆  VISUTE Gaming Console\033[0m\n'
tr -d '\0' </proc/device-tree/model; echo
ask(){ read -rp "$1 [Y/n] " reply; [[ $reply != [nN]* ]]; }
mkdir -p "$HOME/Games" "$HOME/.config/visute"
donefile=$HOME/.config/visute/ready
if [[ ! -e $donefile || $1 == repair || -e $HOME/.config/visute/repair ]]; then
  nmcli device status
  until curl -fsS --max-time 12 https://github.com/robots.txt >/dev/null; do
    echo "Connect Ethernet or configure Wi-Fi. Set your wireless country first if required."
    select opt in "Network settings" "Wireless country and system settings" Retry Shell; do
      case $REPLY in 1) sudo nmtui;; 2) sudo raspi-config;; 4) exit;; esac
      break
    done
  done
  ask "Install the graphical console and phone receiver?" || exit 0
  rev=$(cat revision)
  if [[ $rev =~ ^[0-9a-f]{40}$ ]]; then
    for f in console.py pad.html; do
      if curl --max-time 20 -fsSL "https://raw.githubusercontent.com/vidit-shringi/consoli-py/$rev/$f" | cmp -s "$f" -; then
        echo "$f matches the GitHub release"
      else echo "Using bundled $f"; fi
    done
  fi
  sudo bash /opt/visute/install-games.sh --system
  if [[ ! -e $donefile ]]; then
    rm -f "$HOME/.config/visute/selection"
    startx /usr/bin/python3 /opt/visute/ui.py -- :0 vt1
    [[ -f "$HOME/.config/visute/selection" ]] || exit 0
    cp "$HOME/.config/visute/selection" "$HOME/.config/visute/selection-v10"
  fi
  bash /opt/visute/install-games.sh --user
  cp version "$HOME/.config/visute/gaming-version"
  if [[ ! -e $donefile ]] && ask "Enable automatic local login on boot? Anyone with physical access can use your account."; then sudo raspi-config nonint do_boot_behaviour B2; fi
  touch "$donefile"
  rm -f "$HOME/.config/visute/repair"
fi
if ! cmp -s version "$HOME/.config/visute/gaming-version"; then
  echo "VISUTE • Installing console software. Your games and saves stay in place."
  if bash /opt/visute/install-games.sh --first-boot; then
    cp version "$HOME/.config/visute/gaming-version"
  else
    echo "Incomplete setup. Use Settings → A to retry. Offline play remains available."
    sleep 3
  fi
fi
request=$HOME/.config/visute/update-request
rm -f "$request"
startx /bin/bash /opt/visute/session.sh -- :0 vt1
if [[ -f $request ]]; then
  read -r tag digest < "$request"
  rm -f "$request"
  cd "$HOME"
  if sudo /usr/bin/python3 -I /opt/visute/updater.py "$tag" "$digest"; then
    if [[ $tag == reinstall-* ]]; then rm -f "$HOME/.config/visute/gaming-version"; fi
    echo "Restarting VISUTE. Reconnect your phone after launch."
    sleep 2
  else
    read -rp "Press Enter to return to VISUTE." unused || true
  fi
  exec bash /opt/visute/setup.sh
fi
if [[ -e $HOME/.config/visute/repair ]]; then
  rm -f "$HOME/.config/visute/repair"
  exec bash /opt/visute/setup.sh repair
fi
