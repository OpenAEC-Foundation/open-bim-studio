#!/usr/bin/env bash
# Checks the import direction between the modules (module split design §4):
# a file may import its own module, the kernel, lib/, and modules of a lower
# layer; programs (ui/shell, tests) may import anything. The layers:
#   0 kernel   1 bim, localisation   2 services (viewer, exchange/*, ifc, views/*, materials,
#   automation, ui/editor)   3 elements/*, pattern/*
#   4 structural/*, architectural/*, mep/*   5 ui/properties   6 ui/panels
#   7 ui/shell
# The tree still carries edges from before the split (the editor framework
# importing element modules, services importing each other). Those are listed
# in scripts/layer-baseline.txt; this script fails only on an edge that is not
# in the baseline, so the count can go down but never up. Run with
# `--write-baseline` to record the current edges after removing some.
#
# The kernel seam (module split plan, phase E): kernel/brep and kernel/acis
# are the library behind kernel/api; application modules import kernel/api,
# kernel/core, kernel/fast, kernel/planar and kernel/nurbs only. Tests may
# still import the library's source for their own comparisons.
#
# The library units of docs/superpowers/specs/2026-11-30-ui-compile-units-design.md
# live in units/<name>/; their facades are interfaces, in layer 1 beside
# bim, whatever they stand for: the
# drawing library (units/drawing) holds the DXF, DWG, PDF and SVG writers and
# the DXF reader; other modules import its facades (units/drawing/cad.dl,
# pages.dl and dxf_reference.dl), never those sources, or the program
# compiles them again.
set -euo pipefail
# One collation on every machine, so the sorted edges and the baseline compare.
export LC_ALL=C
cd "$(dirname "$0")/.."
modules="bim viewer exchange ifc views materials localisation automation ui elements pattern structural architectural mep"
layer_of() {
    case "$1" in
        kernel/*|lib/*) echo 0 ;;
        bim/*|localisation/*) echo 1 ;;
        units/*) echo 1 ;;
        viewer/*|exchange/*|ifc/*|views/*|materials/*|localisation/*|automation/*|ui/editor/*) echo 2 ;;
        elements/*|pattern/*) echo 3 ;;
        structural/*|architectural/*|mep/*) echo 4 ;;
        ui/properties/*) echo 5 ;;
        ui/panels/*) echo 6 ;;
        ui/shell/*|generated/*) echo 7 ;;
        *) echo 9 ;;
    esac
}
module_of() {
    case "$1" in
        kernel/*|lib/*) echo kernel ;;
        exchange/*|views/*|elements/*|pattern/*|structural/*|architectural/*|mep/*|ui/*|units/*) echo "${1%/*}" | cut -d/ -f1-2 ;;
        *) echo "${1%%/*}" ;;
    esac
}
# shellcheck disable=SC2086
seam=$(grep -rnoE '^import kernel/(brep|acis)/[^[:space:]]+' --include='*.dl' --exclude-dir=tests $modules 2>/dev/null || true)
if [ -n "$seam" ]; then
    echo "application modules importing the kernel library's source instead of kernel/api:"
    echo "$seam"
    exit 1
fi
drawing_sources='exchange/dxf_dwg/(bim_dxf_write|bim_dwg_write|bim_dwg_bits|bim_dxf_reference|bim_sat_text)\.dl|views/export/[^[:space:]]+'
# shellcheck disable=SC2086
drawing=$(grep -rnoE "^import ($drawing_sources)" --include='*.dl' --exclude-dir=tests $modules 2>/dev/null \
    | grep -vE '^(exchange/dxf_dwg|views/export)/' || true)
if [ -n "$drawing" ]; then
    echo "modules importing the drawing library's sources instead of its facades in units/drawing:"
    echo "$drawing"
    exit 1
fi
# The units written by tools/unit_seam.py (units/<name>/UNIT): no module file
# outside a unit imports one of its files; it imports the file's facade. A
# file inside a unit imports another unit's file through its own unit's
# below files (units/<its unit>/below/), never through a facade, which would
# compile every call any program makes into the unit's library.
python_bin=python3
if [[ ${OS:-} == Windows_NT ]] && command -v python >/dev/null; then
    python_bin=python
fi
unit_sources=$("$python_bin" -B - <<'PYTHON'
import pathlib, re, sys
files = {}
for spec in sorted(pathlib.Path("units").glob("*/UNIT")):
    for line in spec.read_text(encoding="utf-8").splitlines():
        if line.startswith("files:"):
            for name in line[len("files:"):].split():
                files[name] = spec.parent.name
roots = "bim viewer exchange ifc views materials localisation automation ui elements pattern structural architectural mep".split()
for root in roots:
    for path in sorted(pathlib.Path(root).rglob("*.dl")):
        if "tests" in path.parts:
            continue
        home = files.get(path.as_posix())
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = re.match(r"import (\S+)", line)
            if not match:
                continue
            target = match.group(1)
            stand_in = re.match(r"units/([^/]+)/(facade|below)/(.+)$", target)
            if home is None and target in files:
                print(f"{path}:{number}: {line} (units/{files[target]}/facade/{target})")
            elif home is None and stand_in and stand_in.group(2) == "below":
                print(f"{path}:{number}: {line} (a below file is for the files of unit {stand_in.group(1)})")
            elif home is not None and stand_in and (stand_in.group(2) == "facade" or stand_in.group(1) != home):
                print(f"{path}:{number}: {line} (units/{home}/below/{stand_in.group(3)})")
            elif home is not None and target in files and files[target] != home:
                print(f"{path}:{number}: {line} (units/{home}/below/{target})")
PYTHON
)
if [ -n "$unit_sources" ]; then
    echo "modules importing a library unit's file other than through its facade or their own unit's below file (tools/unit_seam.py imports):"
    echo "$unit_sources"
    exit 1
fi
# shellcheck disable=SC2086
edges=$(grep -rnoE '^import [^[:space:]]+' --include='*.dl' \
    --exclude-dir=tests --exclude-dir=reference --exclude-dir=docs --exclude-dir=build --exclude-dir=generated --exclude-dir=tools \
    $modules 2>/dev/null \
    | while IFS=: read -r file _ line; do
        target=${line#import }
        from_layer=$(layer_of "$file"); to_layer=$(layer_of "$target")
        from_module=$(module_of "$file"); to_module=$(module_of "$target")
        if [ "$from_layer" = 7 ]; then continue; fi
        if [ "$to_layer" -lt "$from_layer" ] || [ "$to_module" = "$from_module" ]; then continue; fi
        echo "$from_module -> $target"
    done | sort -u)
if [ "${1:-}" = "--write-baseline" ]; then
    printf '%s\n' "$edges" > scripts/layer-baseline.txt
    echo "baseline: $(printf '%s\n' "$edges" | grep -c .) edges"
    exit 0
fi
# The baseline may carry CRLF line ends in a Windows working copy.
new=$(comm -23 <(printf '%s\n' "$edges" | sort -u) <(tr -d '\r' < scripts/layer-baseline.txt 2>/dev/null | sort -u))
if [ -n "$new" ]; then
    echo "import edges against the layer order that are not in scripts/layer-baseline.txt:"
    echo "$new"
    exit 1
fi
