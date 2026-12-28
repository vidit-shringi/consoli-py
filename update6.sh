#!/bin/bash
set -euo pipefail
app=/opt/visute
rev=9484a5ccb659c6b22f499bc76b0b93d178bc9bbd
cd "$HOME"
if [[ ! -f $app/setup.sh || ! -f $app/console.py || ! -f $app/revision || -L $app ]] || ! grep -q 'VERSION_CODENAME=trixie' /etc/os-release; then
  echo 'Requires an existing VISUTE preview on Raspberry Pi OS Trixie. No changes made.'; exit 1
fi
if [[ $(cat "$app/revision") == "$rev" ]]; then echo 'Preview 6 already installed.'; exit 0; fi
if [[ -n ${DISPLAY:-} ]] || pgrep -f '^.*python3 +(/opt/visute/)?(console|ui)\.py( |$)' >/dev/null; then
  echo 'Quit the game and press Q in VISUTE before updating.'; exit 1
fi
if ! python3 -c "import tkinter, aiohttp, qrcode, evdev; from PIL import ImageTk" 2>/dev/null; then
  echo "Missing launcher dependencies. Install them before updating."
  sudo apt-get update
  sudo apt-get install python3-tk python3-aiohttp python3-evdev python3-qrcode python3-pil.imagetk
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
echo 'Downloading VISUTE Preview 6...'
files=(session.sh setup.sh console.py ui.py catalog.py pixelboost.py pad.html systems.webp drift.webp boost.glsl boost2.glslp boost3.glslp boost4.glslp)
for f in "${files[@]}"; do
  curl -fsSL --proto '=https' --proto-redir '=https' --max-time 60 --retry 2 "https://raw.githubusercontent.com/vidit-shringi/consoli-py/$rev/$f" -o "$f"
done
sha256sum -c - <<'HASHES'
9ecc0102a92c07319a33e26292c1cfccd1096cd98924f50f77fb98601357f546  session.sh
b7da4244a75608d4a93547823e1520d151a767c9768e61ac5f9145b7715d6d03  setup.sh
005272fca62efdb01ffba99354df6ebc425f68aa30fae498523465f7599289df  console.py
44144915dfc21424af552ee00a0584826e8a6d97b303c06c26be83c33ab0da48  ui.py
da3fbb466683a14159430a2d79705316c810243354c2dc86e5d2ce94eb62ecaf  catalog.py
2dc5ce9dc9af0a52d3567205b6139064783b1f3e8e50e0b2e1d366cd483d6a93  pixelboost.py
2d57e324edb7f91e46d5dfd6027c6c52f2f0fb7bd127e094f9abd2be520855d7  pad.html
4b3f0fa47d3bd20aebf039d6b9419940fab9b8f6a545177bc36720dcbdfa9e61  systems.webp
976ca71a92d4731e44dcb00b76ebc5c8bb3151ee4734183c169e0d2b82bd97b7  drift.webp
5979868a5fc5a49104f6e25567af2769024af27e19997b4ad56d0862495fef58  boost.glsl
998be2a1ba538da528329f17b38d7481984d68431f36ea380d6a969e1aec34ef  boost2.glslp
e13b2f78fb373b7e1ab6caa1a08609b12ba77beff2d12487d61f14930fbd9395  boost3.glslp
ed9d11e280dc62eab7d90105825f79e2c7ecad6e6c45bc6530464ac9de6668b1  boost4.glslp
HASHES
bash -n setup.sh
bash -n session.sh
python3 -m py_compile console.py ui.py catalog.py pixelboost.py
for mode in ultra crt; do
  { echo "#define ${mode^^}"; cat boost.glsl; } > "$mode.glsl"
done
echo "$rev" > revision
sudo bash -eu -s -- "$app" "${files[@]}" ultra.glsl crt.glsl revision <<'INSTALL'
app=$1
shift
exec 9>/opt/.visute-update.lock
flock -n 9
stage=$(mktemp -d /opt/.visute6.XXXXXXXX)
backup=$app.before-${stage##*.}
trap 'if [[ ! -e $app && -d $backup ]]; then mv -T "$backup" "$app"; fi; rm -rf "$stage"' EXIT
install -m644 "$@" "$stage/"
chmod 755 "$stage"
mv -T "$app" "$backup"
mv -T "$stage" "$app"
echo "Previous launcher stored in $backup"
INSTALL
echo 'Preview 6 installed. Run sudo reboot, then reload the controller from your Pi.'
