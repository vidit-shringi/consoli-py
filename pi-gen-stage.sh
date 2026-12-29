#!/bin/bash -e
# Source from a trusted pi-gen 00-run.sh after the OS and user are created.
# VISUTE_SRC points to a clean repository checkout on the build host.
: "${ROOTFS_DIR:?Load pi-gen first}" "${VISUTE_SRC:?Set VISUTE_SRC to a clean consoli-py checkout}"
type on_chroot >/dev/null
(
  cd "$VISUTE_SRC"
  python3 package.py
  install -d "$ROOTFS_DIR/opt/visute"
  python3 -m zipfile -e VISUTE-framework.zip "$ROOTFS_DIR/opt/visute"
  chmod 644 "$ROOTFS_DIR"/opt/visute/*
)
on_chroot <<'CHROOT'
set -e
cd /opt/visute
bash install-games.sh --image
CHROOT
if [[ ${VISUTE_PRELOAD:-0} == 1 ]]; then
  on_chroot <<'CHROOT'
set -e
user=$(getent passwd 1000 | cut -d: -f1)
test -n "$user"
cd /opt/visute
runuser -u "$user" -- bash install-games.sh --user
CHROOT
fi
