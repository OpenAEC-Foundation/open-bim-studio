#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Run on Ubuntu with spirv-tools to prepare the Intel Mac artifact.
set -euo pipefail
stage=$(mktemp -d)
tar -xzf "$1" -C "$stage"
test -x "$stage/bin/open-bim-studio"
# MoltenVK can omit a storage buffer parameter in translated helper functions.
for shader in "$stage"/shaders/*.spv; do
  spirv-opt --merge-return --inline-entry-points-exhaustive \
    --eliminate-dead-functions "$shader" -o "$shader.tmp"
  spirv-val "$shader.tmp"
  mv "$shader.tmp" "$shader"
done
# Virtual Metal devices abort when creating indirect argument encoders.
cat > "$stage/Open-BIM-Studio.command" <<'LAUNCH'
#!/bin/sh
export MVK_CONFIG_USE_METAL_ARGUMENT_BUFFERS=0
exec "$(dirname "$0")/bin/open-bim-studio" "$@"
LAUNCH
chmod +x "$stage/Open-BIM-Studio.command"
tar -czf "$2" -C "$stage" .
