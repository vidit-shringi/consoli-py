#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for mode in ENHANCED ULTRA CRT; do
  for version in 100 120 130; do
    for stage in vert frag; do
      define=VERTEX
      if [[ $stage == frag ]]; then define=FRAGMENT; fi
      { echo "#version $version"; echo "#define $mode"; echo "#define $define"; cat boost.glsl; } > "$tmp/boost.$stage"
    done
    glslangValidator -l "$tmp/boost.vert" "$tmp/boost.frag"
  done
done
echo 'All shader variants compiled and linked'
