#!/bin/bash
set -euo pipefail
bash -n setup.sh
python3 -m py_compile console.py ui.py catalog.py pixelboost.py
grep -q "Arcade Pro" pad.html
test -s drift.webp && test -s systems.webp
arch=${1:-arm64}
case $arch in arm64) slug=raspios_lite_arm64;; armhf) slug=raspios_lite_armhf;; *) exit 2;; esac
name=VISUTE-$arch.img
url=$(curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 -o base.xz -w '%{url_effective}' "https://downloads.raspberrypi.com/${slug}_latest")
[[ $url == https://*/*.img.xz ]]
src=https://downloads.raspberrypi.com/${url#https://*/}
hash=$(curl -fsS --retry 3 "$src.sha256" | awk 'NR==1{print $1}')
[[ $hash =~ ^[a-f0-9]{64}$ ]]
echo "$hash  base.xz" | sha256sum -c -
xz -dc base.xz > "$name"
root=$(mktemp -d)
loop=$(sudo losetup --find --show --partscan "$name")
cleanup(){ sudo umount "$root" || true; sudo losetup -d "$loop"; }
trap cleanup EXIT
sudo udevadm settle
sudo mount "${loop}p2" "$root"
sudo grep -q trixie "$root/etc/os-release"
sudo mkdir -p "$root/opt/visute"
sudo install -m644 boost.glsl boost*.glslp "$root/opt/visute/"
for mode in ultra crt; do
  { echo "#define ${mode^^}"; cat boost.glsl; } | sudo tee "$root/opt/visute/$mode.glsl" >/dev/null
done
sudo install -m644 session.sh setup.sh console.py ui.py catalog.py pixelboost.py pad.html systems.webp drift.webp "$root/opt/visute/"
printf '%s\n' "${GITHUB_SHA:-local}" | sudo tee "$root/opt/visute/revision"
sudo tee "$root/etc/profile.d/visute.sh" >/dev/null <<'PROFILE'
if [ "$(tty 2>/dev/null)" = /dev/tty1 ] && [ "$(id -u)" = 1000 ] && [ -z "${DISPLAY:-}" ]; then
  bash /opt/visute/setup.sh
fi
PROFILE
sudo sed -i '1i VISUTE Gaming Console' "$root/etc/issue"
sudo cmp console.py "$root/opt/visute/console.py"
sudo umount "$root"
sudo e2fsck -fn "${loop}p2"
sudo losetup -d "$loop"
trap - EXIT
xz -T2 -2 "$name"
xz -t "$name.xz"
sha256sum "$name.xz" > SHA256SUMS
echo "# Base $src $hash" >> SHA256SUMS
