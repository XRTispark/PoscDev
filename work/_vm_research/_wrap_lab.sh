#!/bin/sh
# Wrapper replacing loli-frame-lab: log argv, then force --direct mode
# (bypass the DRM overlay/pen-owner takeover that fails on bochs-drm VM).
D=/userdisk/secondary/miniapp/data/mini_app/pkg/8001687764241362/a/assets/runtime
LOG=/userdisk/loli-frame-lab/wrapper.log
{
  echo "=== spawn $(date) argc=$# ==="
  i=0
  for a in "$@"; do echo "argv[$i]=$a"; i=$((i+1)); done
  echo "PWD=$PWD"
} >> "$LOG" 2>&1
exec "$D/loli-frame-lab.real" --assets "$D/assets" --direct --width 960 --height 266
