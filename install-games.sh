#!/usr/bin/env bash
# VISUTE Trixie. System changes and user downloads have separate trust boundaries.
set -Eeuo pipefail
cd -- "$(dirname -- "$(readlink -f -- "$0")")"
export PATH=/usr/sbin:/usr/bin:/sbin:/bin:/usr/games
mode=${1:---first-boot}
system_install() {
  (( EUID == 0 )) || { echo 'Use sudo for --image / --system.' >&2; exit 1; }
  grep -q '^VERSION_CODENAME=trixie' /etc/os-release || { echo 'Requires Raspberry Pi OS Trixie.'; exit 1; }
  case $(dpkg --print-architecture) in arm64|armhf) ;; *) echo 'ARM only'; exit 1;; esac
  export DEBIAN_FRONTEND=noninteractive
  apt-get update
  apt-get install -y --no-install-recommends python3 ca-certificates
  local -a base optional candidates=()
  read -ra base <<< "$(python3 -I -c 'import json;print(*json.load(open("games.json"))["packages"])')"
  read -ra optional <<< "$(python3 -I -c 'import json;print(*json.load(open("games.json"))["optional_packages"])')"
  apt-get install -y --no-install-recommends "${base[@]}"
  local item
  for item in "${optional[@]}"; do
    if apt-cache show "$item" >/dev/null 2>&1; then candidates+=("$item"); fi
  done
  if ((${#candidates[@]})); then
    apt-get install -y --no-install-recommends "${candidates[@]}" || {
      for item in "${candidates[@]}"; do apt-get install -y --no-install-recommends "$item" || echo "Optional package skipped $item"; done
    }
  fi
  install -d /opt/gaming /etc/modules-load.d /etc/udev/rules.d
  if [[ ! -e /roms && ! -L /roms ]]; then
    player_home=$(getent passwd 1000 | cut -d: -f6 || true)
    if [[ $player_home == /home/* ]]; then ln -s "$player_home/roms" /roms; fi
  fi
  install -m755 run-game.sh /opt/gaming/run-game
  install -m644 games.json gaming.py city.py /opt/gaming/
  printf '%s\n' 'KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess"' >/etc/udev/rules.d/70-visute.rules
  echo uinput >/etc/modules-load.d/visute.conf
  if [[ $mode == --image ]]; then
    # Called in pi-gen's on_chroot from a clean checkout or extracted framework.
    install -d /opt/visute
    if [[ $PWD != /opt/visute ]]; then
      if [[ -f package.py ]]; then python3 package.py; unzip -qo VISUTE-framework.zip -d /opt/visute
      else install -m644 ./*.{py,sh,b64,webp,html,glsl,glslp,json} revision version /opt/visute/; fi
    fi
    cat >/etc/profile.d/visute.sh <<'PROFILE'
if [ "$(tty 2>/dev/null)" = /dev/tty1 ] && [ "$(id -u)" = 1000 ] && [ -z "${DISPLAY:-}" ]; then
  bash /opt/visute/setup.sh
fi
PROFILE
  else
    udevadm control --reload-rules
    modprobe uinput
    udevadm trigger --subsystem-match=misc --action=add
    udevadm settle
  fi
  if [[ -f /opt/visute/version ]]; then cp /opt/visute/version /opt/gaming/version; fi
}
as_player() {
  (( EUID != 0 )) || { echo 'Run as the player, without sudo.' >&2; exit 1; }
  mkdir -p "$HOME"/{Games,.config/visute,roms/{ports,psp,psx,dreamcast,n64,gba,nds,bios/dc}}
  exec 8>"$HOME/.config/visute/install.lock"
  flock -n 8 || { echo 'Installer already running'; exit 1; }
  python3 gaming.py configure
  if [[ $mode != --configure ]]; then
    if [[ $(dpkg --print-architecture) == arm64 ]] && { [[ ! -f $HOME/.config/visute/selection-v10 ]] || grep -Fxq psp "$HOME/.config/visute/selection-v10"; }; then
      app=$(python3 -c 'import json;print(json.load(open("games.json"))["psp"]["app"])')
      if ! flatpak info --user "$app" >/dev/null 2>&1; then
        flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo &&
        flatpak install --user --noninteractive -y flathub "$app" || echo 'PPSSPP unavailable. Retry with repair.'
      fi
    fi
    if ! command -v moonlight-qt >/dev/null && [[ $(dpkg --print-architecture) == arm64 ]]; then
      app=$(python3 -c 'import json;print(json.load(open("games.json"))["moonlight"])')
      if ! flatpak info "$app" >/dev/null 2>&1; then
        flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo &&
        flatpak install --user --noninteractive -y flathub "$app" || echo 'Moonlight unavailable. Retry via Settings → A.'
      fi
    fi
    python3 gaming.py provision
    python3 gaming.py verify | tee "$HOME/.config/visute/verification.txt"
  fi
}
case "$mode" in
  --image|--system) system_install ;;
  --configure|--user) as_player ;;
  --verify) python3 gaming.py verify ;;
  --first-boot)
    (( EUID != 0 )) || { echo 'Run as player. The package step invokes sudo.'; exit 1; }
    if [[ ! -f version ]] || ! cmp -s version /opt/gaming/version; then sudo bash "$PWD/install-games.sh" --system; fi
    as_player ;;
  *) echo 'Use --image, --system, --user, --configure, --verify or --first-boot'; exit 2 ;;
esac
