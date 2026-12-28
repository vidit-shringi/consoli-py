#!/bin/bash
set -e
cd /opt/visute
printf '\033[2J\033[H\033[96m◆  VISUTE Gaming Console\033[0m\n'
tr -d '\0' </proc/device-tree/model; echo
ask(){ read -rp "$1 [Y/n] " reply; [[ $reply != [nN]* ]]; }
pkg(){ sudo apt-get install -y --no-install-recommends "$@"; }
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
  sudo apt-get update
  pkg xserver-xorg xinit xauth openbox python3-tk python3-aiohttp python3-evdev python3-qrcode python3-pil.imagetk retroarch libgl1-mesa-dri dbus-x11 fonts-dejavu-core x11-xserver-utils dnsmasq-base polkitd alsa-utils
  choice=$HOME/.config/visute/selection
  rm -f "$choice"
  startx /usr/bin/python3 /opt/visute/ui.py -- :0 vt1
  [[ -f "$choice" ]] || exit 0
  for row in 'mgba GBA' 'gambatte Game_Boy_Color' 'nestopia NES' 'bsnes-mercury-performance SNES' 'genesisplusgx Mega_Drive' 'mupen64plus-next Nintendo_64'; do
    read -r core label <<< "$row"
    if grep -Fxq "$core" "$choice"; then
      pkg "libretro-$core" || echo "Core unavailable for this system. Skipping."
    fi
  done
  if [[ $(dpkg --print-architecture) == arm64 ]] && grep -Fxq psp "$choice"; then
    (pkg flatpak && flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo && flatpak install --user -y flathub org.ppsspp.PPSSPP) || echo "PSP setup failed. Retry via repair."
  fi
  echo 'KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/70-visute.rules
  echo uinput | sudo tee /etc/modules-load.d/visute.conf
  sudo udevadm control --reload-rules
  sudo modprobe uinput
  sudo udevadm trigger --subsystem-match=misc --action=add
  sudo udevadm settle
  if ask "Enable automatic local login on boot? Anyone with physical access can use your account."; then sudo raspi-config nonint do_boot_behaviour B2; fi
  touch "$donefile"
  rm -f "$HOME/.config/visute/repair"
fi
request=$HOME/.config/visute/update-request
rm -f "$request"
startx /bin/bash /opt/visute/session.sh -- :0 vt1
if [[ -f $request ]]; then
  read -r tag digest < "$request"
  rm -f "$request"
  cd "$HOME"
  if sudo /usr/bin/python3 -I /opt/visute/updater.py "$tag" "$digest"; then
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
