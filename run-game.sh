#!/usr/bin/env bash
set -euo pipefail
export PATH="/usr/games:$PATH"
base="$HOME/roms"
ports="$base/ports"
pm="$HOME/.local/share/PortMaster"
data="$HOME/.local/share/visute"
cfg="$HOME/.config/visute"
fail(){ echo "$*" >&2; exit 3; }
case "${1:-}" in
  ports) exec bash "$2" ;;
  port)
    case "$2" in
      Mineclonia)
        [[ -f $HOME/.minetest/games/mineclonia/game.conf ]] || fail 'Mineclonia missing. Retry game setup.'
        cmd=(luanti --config "$cfg/mineclonia.conf" --gameid mineclonia --world "$HOME/.minetest/worlds/visute" --go)
        mkdir -p "$HOME/.minetest/worlds"
        if [[ -x $pm/gptokeyb && -r $cfg/mineclonia.gptk ]]; then
          "$pm/gptokeyb" luanti -c "$cfg/mineclonia.gptk" &
          helper=$!
          trap 'kill "$helper" 2>/dev/null || true' EXIT
          "${cmd[@]}"; exit
        fi
        exec "${cmd[@]}" ;;
      PortMaster) cd "$pm"; exec bash PortMaster.sh ;;
      GTA-III|GTA-Vice-City) exec python3 "$(dirname "$(readlink -f "$0")")/city.py" "$2" ;;
      java-1.7.10|java-1.12.2|bedrock-arm64)
        cd "$ports/$2"
        [[ -x ./launch.sh ]] || fail "Add an executable licensed launcher at $PWD/launch.sh"
        export VISUTE_EDITION="$2" VISUTE_RUNTIME_DIR="$pm/libs"
        exec ./launch.sh ;;
      *) fail 'Unknown port' ;;
    esac ;;
  psp) exec flatpak run --filesystem="$base/psp:ro" --filesystem="$HOME/Games:ro" org.ppsspp.PPSSPP "$2" ;;
  duckstation) exec "$data/DuckStation" -fullscreen -batch "$2" ;;
  gba|psx|nds|dreamcast|n64)
    lib=$(cd /opt/gaming && python3 -c 'import gaming,sys;print(gaming.core(gaming.M["systems"][sys.argv[1]][1]) or "")' "$1")
    [[ -f $lib ]] || fail "Missing core for $1"
    exec retroarch -f --appendconfig "$cfg/retroarch.cfg" -L "$lib" "$2" ;;
  *) fail 'Unknown game system' ;;
esac
