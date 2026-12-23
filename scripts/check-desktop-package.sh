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

document = json.loads(Path("demo-pavilion.ifcx").read_bytes())
version = document["header"]["openaecSchema"]
assert version == "2026.52.1"
assert any(f"/ifcx-schema/releases/download/v{version}/openaec.ifcx" in entry["uri"] for entry in document["imports"])
nodes = {node["path"]: node.get("attributes") or {} for node in document["data"]}
classes = {path: attributes.get("bsi::ifc::class", {}).get("code") for path, attributes in nodes.items()}
assert any("openaec::project::metadata" in attributes for attributes in nodes.values())
filled = []
for path, attributes in nodes.items():
    if "openaec::opening" in attributes:
        opening = attributes["openaec::opening"]
        assert classes[opening["host"]] in ("IfcWall", "IfcCurtainWall"), opening
        assert all(attributes["bsi::ifc::prop::" + size] > 0 for size in ("Width", "Height", "Depth")), path
        filled += opening["fills"]
fillings = [path for path, code in classes.items() if code in ("IfcDoor", "IfcWindow")]
assert fillings and sorted(filled) == sorted(fillings), (filled, fillings)
print(len(nodes), "IFCX nodes,", len(fillings), "doors and windows")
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
