#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Check IFC command mode on a supplied executable without opening a desktop."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def verify(program):
    entry = (ROOT / "ui/shell/main.dl").read_text(encoding="utf-8")
    assert entry.index('"--export-ifc"') < entry.index('set startedAt to the bim microseconds now')
    with tempfile.TemporaryDirectory(prefix="Studio IFC ") as folder:
        work = Path(folder)
        source = work / "element one.BIM"
        sample = (ROOT / "tests/models/reinforcement-beam.bim").read_bytes()
        source.write_bytes(sample)
        output = work / "element one.IFC"

        def run(*args, expected=0, structured=True):
            cmd = [program, "--export-ifc", *args]
            if structured:
                cmd.append("--json")
            result = subprocess.run(cmd, cwd=work, capture_output=True, timeout=30)
            assert result.returncode == expected, (cmd, result.returncode, result.stdout, result.stderr)
            assert source.read_bytes() == sample
            if structured:
                record = json.loads(result.stdout)
                assert record["ok"] == (expected == 0) and record["message"], record
                return record
            assert b"IFC" in result.stdout, result.stdout

        run(expected=2)
        run("missing.bim", output, expected=3)
        run("file.dwg", output, expected=2)
        run(source, source, expected=2)
        run(source, output, "--schema", "IFC2X3", expected=2)
        run(source, output, "--config", "missing.txt", expected=2)
        run(source, output, "--unknown", expected=2)
        run(source, output, "--schema", expected=2)
        run(source, output, "--schema", "IFC4", "--schema", "IFC4", expected=2)
        (work / "broken.bim").write_bytes(b"not a model")
        run("broken.bim", output, expected=3)
        run(source, work / "missing" / "out.ifc", expected=4)
        assert not output.exists()
        record = run(source, output)
        assert record["schema"] == "IFC4"
        text = output.read_bytes()
        assert b"FILE_SCHEMA(('IFC4'))" in text and b"IFCBEAM(" in text
        run(source, output, expected=4)
        assert output.read_bytes() == text
        config = work / "options.txt"
        config.write_bytes(b"schema=IFC4.3\r\nphase=Construction\r\n")
        run(source, "second.ifc", "--config", config)
        text = (work / "second.ifc").read_bytes()
        assert b"FILE_SCHEMA(('IFC4X3_ADD2'))" in text and b"'Construction'" in text
        assert b"END-ISO-10303-21;" in text
        run(source, "third.ifc", "--config", config, "--schema", "IFC4", structured=False)
        assert b"FILE_SCHEMA(('IFC4'))" in (work / "third.ifc").read_bytes()
        config.write_bytes(b"unsupported=true\n")
        run(source, "fourth.ifc", "--config", config, expected=2)
        assert not (work / "fourth.ifc").exists()
        print("IFC CLI checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    verify(parser.parse_args().program.resolve())
