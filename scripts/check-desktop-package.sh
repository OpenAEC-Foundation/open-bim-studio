#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Run from an empty directory to ensure exports come from this invocation.
set -euo pipefail
home=$(cd "$1" && pwd)
out=$(mktemp -d)
cd "$out"
"$home/bin/open-bim-studio" --self-test
case "$(uname -s)" in
  Linux)
    timeout 300 xvfb-run -a -s '-screen 0 1920x1080x24' \
      "$home/bin/open-bim-studio" --pavilion --export-sheets
    ;;
  Darwin)
    test -s "$home/lib/libharfbuzz.0.dylib"
    "$home/Open-BIM-Studio.command" --pavilion --export-sheets
    ;;
  *) exit 2 ;;
esac
python3 - <<'PY'
import json
from pathlib import Path
import xml.etree.ElementTree as ET

assert json.loads(Path("demo-pavilion.ifcx").read_bytes())
assert Path("demo-pavilion.ifcxb").stat().st_size > 1000
pdf = list(Path(".").glob("*.pdf"))
svg = list(Path(".").glob("*.svg"))
print(pdf, svg)
assert len(pdf) == len(svg) == 2
for path in pdf:
    assert path.read_bytes().startswith(b"%PDF")
for path in svg:
    assert ET.parse(path).getroot().tag.endswith("svg")
PY
