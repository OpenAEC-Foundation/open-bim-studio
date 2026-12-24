# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Check a test driver or a Studio binary that supports --model-stdio."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def verify(program):
    entry = (Path(__file__).parents[1] / "ui/shell/main.dl").read_text(encoding="utf-8")
    assert entry.index('"--model-stdio"') < entry.index('set startedAt to the bim microseconds now')
    total = "schedule\nSELECT count(*) AS n, sum(length) AS metres FROM walls"
    commands = ["ping", "wall\n0\n0\n5\n0", total, "undo", "state", "redo", total,
                "unknown", "schedule\nSELECT net_area FROM slabs", "state"]
    frames = b"".join(f"{n}\n{cmd}\n\0".encode() for n, cmd in enumerate(commands))

    with tempfile.TemporaryDirectory() as work:
        def run(data, expected=0):
            p = subprocess.run([program, "--model-stdio"], input=data, capture_output=True,
                               cwd=work, env={k: v for k, v in os.environ.items()
                                              if k not in ("DISPLAY", "WAYLAND_DISPLAY")}, timeout=30)
            assert p.returncode == expected, (p.returncode, p.stderr[:200], p.stdout[:200])
            return [json.loads(row) for row in p.stdout.splitlines()]
        answers = run(frames)
        assert len(answers) == len(commands)
        assert answers[0]["version"] == "open-bim-studio-api 1"
        assert answers[1]["ok"] and "1,5.000" in answers[2]["csv"]
        assert answers[3]["ok"] and answers[4]["walls"] == 0
        assert answers[5]["ok"] and answers[6] == answers[2]
        assert not answers[7]["ok"] and answers[8]["rows"] == 0
        assert answers[9]["walls"] == 1
        assert run(b"0\nstate\n\0")[0]["walls"] == 0
        assert not run(b"0\nwall\n0\n0\n5", 2)
        assert not run(b"x" * (2**21 + 1), 2)
        assert not list(Path(work).iterdir())
    cli = Path(__file__).resolve().parents[1] / "automation/mcp/bim-cli"
    env = {**os.environ, "OPEN_BIM_STUDIO_BINARY": str(program)}
    for setting in ("OPEN_BIM_STUDIO_API_FOLDER", "DISPLAY", "WAYLAND_DISPLAY"):
        env.pop(setting, None)
    wall = {"command": "wall.create", "params": {"x1": 0, "y1": 0, "x2": 5, "y2": 0}}
    query = {"command": "schedule.query", "params": {"sql": "SELECT sum(length) AS metres FROM walls"}}
    batch = {"commands": [wall, query, {"command": "document.undo"}, {"command": "document.inspect"}]}
    proc = subprocess.run([sys.executable, "-B", cli, "run"], env=env, input=json.dumps(batch),
                          text=True, capture_output=True, check=True, timeout=30)
    rows = json.loads(proc.stdout)["results"]
    assert "5.000" in rows[1]["csv"] and rows[3]["walls"] == 0
    requests = [json.dumps({"id": index, "jsonrpc": "2.0", "method": "tools/call",
                            "params": {"name": "bim_command_run", "arguments": {"commands": [command]}}})
                for index, command in enumerate(batch["commands"], 1)]
    proc = subprocess.run([sys.executable, "-B", cli, "mcp"], env=env, input="\n".join(requests) + "\n",
                          text=True, capture_output=True, check=True, timeout=30)
    rows = [json.loads(json.loads(line)["result"]["content"][0]["text"])["results"][0]
            for line in proc.stdout.splitlines()]
    assert "5.000" in rows[1]["csv"] and rows[3]["walls"] == 0
    print("Windowless model session checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    verify(parser.parse_args().program.resolve())
