#!/usr/bin/env python3
"""THROWAWAY SPIKE (see README.md): a client of the rvt-port server, standard library only.

  client.py /absolute/path/model.rvt [--out DIR]   open a file, print a summary and a few
                                                   elements, export what the library offers
  client.py --self-test [--out DIR]                no Revit file needed: the protocol and its
                                                   refusals against an empty compound file

The script starts the server itself on a free port (`--port 0`), and stops it with the
`shutdown` verb. Output goes to DIR (default ~/.cache/obs-loop/rvt-port), never into the
repository.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SERVER = HERE / "target" / "release" / "rvt-port"


class Port:
    """One connection: a JSON line out, a JSON line back."""

    def __init__(self, port: int):
        self.socket = socket.create_connection(("127.0.0.1", port), timeout=600)
        self.reader = self.socket.makefile("rb")
        self.tag = 0

    def ask(self, verb: str, **fields):
        self.tag += 1
        request = {"verb": verb, "tag": self.tag, **fields}
        self.socket.sendall(json.dumps(request).encode("utf-8") + b"\n")
        line = self.reader.readline()
        if not line:
            raise RuntimeError("the server closed the connection")
        answer = json.loads(line)
        answer["bytes"] = len(line)
        assert answer.get("tag") == self.tag, answer
        return answer

    def result(self, verb: str, **fields):
        answer = self.ask(verb, **fields)
        if not answer["ok"]:
            raise RuntimeError(f"{verb}: {answer['error']}")
        print(f"  [{verb}: {answer['ms']} ms, {answer['bytes']} bytes]")
        return answer["result"]


def start_server():
    if not SERVER.exists():
        sys.exit(f"{SERVER} is missing: run `cargo build --release` in {HERE}")
    process = subprocess.Popen([str(SERVER), "--port", "0"], stdout=subprocess.PIPE, text=True)
    line = process.stdout.readline().strip()
    if not line.startswith("rvt-port listening on 127.0.0.1:"):
        process.kill()
        sys.exit(f"unexpected first line from the server: {line!r}")
    port = int(line.rsplit(":", 1)[1])
    print(f"server pid {process.pid} on 127.0.0.1:{port}")
    return process, port


def stop_server(process, port):
    try:
        Port(port).ask("shutdown")
    except OSError:
        pass
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()  # this exact child only
    print(f"server pid {process.pid} stopped, exit code {process.returncode}")


def empty_compound_file() -> bytes:
    """A compound file ([MS-CFB], version 3) with a root entry and nothing else."""
    free, end, fat_sector = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
    header = bytes.fromhex("d0cf11e0a1b11ae1") + bytes(16)
    header += struct.pack("<HHHHH6xIIIIIIIII", 0x3E, 3, 0xFFFE, 9, 6, 0, 1, 1, 0, 4096, end, 0, end, 0)
    header += struct.pack("<109I", 0, *([free] * 108))
    fat = struct.pack("<128I", fat_sector, end, *([free] * 126))
    name = "Root Entry".encode("utf-16-le")
    root = name.ljust(64, b"\0") + struct.pack("<HBBIII", len(name) + 2, 5, 1, free, free, free)
    root += bytes(16 + 4 + 8 + 8) + struct.pack("<IQ", end, 0)
    unused = bytes(64) + struct.pack("<HBBIII", 0, 0, 0, free, free, free) + bytes(16 + 4 + 8 + 8 + 4 + 8)
    assert len(header) == 512 and len(root) == 128 and len(unused) == 128
    return header + fat + root + unused * 3


def expect_refusal(port: Port, why: str, verb: str, **fields):
    answer = port.ask(verb, **fields)
    if answer["ok"]:
        raise AssertionError(f"{why}: expected a refusal, got {answer}")
    print(f"  refused ({why}): {answer['error']}")


def self_test(port: Port, out: Path):
    sample = out / "empty-container.bin"
    sample.write_bytes(empty_compound_file())
    print("ping:", json.dumps(port.result("ping")))

    expect_refusal(port, "no verb", "")
    expect_refusal(port, "unknown verb", "frobnicate")
    expect_refusal(port, "relative path", "open", path="model.rvt")
    expect_refusal(port, "path with ..", "open", path=str(out / ".." / "x.rvt"))
    expect_refusal(port, "missing file", "open", path=str(out / "no-such-file.rvt"))
    not_revit = out / "not-a-compound-file.bin"
    not_revit.write_bytes(b"x" * 600)
    expect_refusal(port, "not a compound file", "open", path=str(not_revit))
    expect_refusal(port, "unknown handle", "levels", handle=999)

    opened = port.result("open", path=str(sample))
    handle = opened["handle"]
    print("open:", json.dumps(opened))
    assert opened["summary"]["element_count"] == 0
    assert port.result("levels", handle=handle) == []
    assert port.result("elements", handle=handle)["total"] == 0
    assert port.result("typed", handle=handle, kind="walls")["total"] == 0
    assert port.result("scene", handle=handle)["batches"] == []
    expect_refusal(port, "no object records", "classes", handle=handle)
    expect_refusal(port, "unknown kind", "typed", handle=handle, kind="spaceships")
    expect_refusal(port, "no such element", "element", handle=handle, id=1)

    for name in ("ifc", "step", "dwg", "dxf"):
        expect_refusal(port, f"no {name} writer", "export", handle=handle, format=name, out=str(out / f"x.{name}"))
    expect_refusal(port, "relative output", "export", handle=handle, format="obj", out="x.obj")
    expect_refusal(port, "output folder missing", "export", handle=handle, format="obj", out=str(out / "missing" / "x.obj"))
    expect_refusal(port, "output is the input", "export", handle=handle, format="obj", out=str(sample), overwrite=True)
    for name in ("rvtm", "obj", "json"):
        target = out / f"self-test.{name}"
        target.unlink(missing_ok=True)
        done = port.result("export", handle=handle, format=name, out=str(target))
        assert target.stat().st_size == done["bytes"], done
        expect_refusal(port, "output exists", "export", handle=handle, format=name, out=str(target))
        port.result("export", handle=handle, format=name, out=str(target), overwrite=True)
    before = sorted(p.name for p in out.iterdir())

    # a second connection sees the same handle; a malformed line does not end a connection
    other = Port(port.socket.getpeername()[1])
    assert other.result("summary", handle=handle)["element_count"] == 0
    other.socket.sendall(b"this is not json\n")
    assert json.loads(other.reader.readline())["ok"] is False
    assert other.result("close", handle=handle) == {"closed": handle}
    expect_refusal(port, "closed handle", "summary", handle=handle)
    assert sorted(p.name for p in out.iterdir()) == before
    convert_test(sample, not_revit, out)
    print("self-test passed")


def convert_test(sample: Path, not_revit: Path, out: Path):
    """The one-shot mode: `rvt-port convert IN OUT` on the empty container and its refusals."""
    target = out / "self-test-convert.json"
    target.unlink(missing_ok=True)
    done = subprocess.run([str(SERVER), "convert", str(sample), str(target)], capture_output=True, text=True)
    assert done.returncode == 0 and done.stderr == "", done
    model = json.loads(target.read_text(encoding="utf-8"))
    assert model["format"] == "rvt-convert" and model["version"] == 1, model
    assert model["units"] == {"length": "ft", "angle": "rad"}, model
    assert model["source"]["element_count"] == 0 and model["source"]["file"] == sample.name, model
    lists = ("levels", "grids", "materials", "compound_types", "walls", "floors", "ceilings", "roofs", "columns",
             "instances", "hosted", "stairs", "stairs_runs", "railings", "segments", "systems", "beams", "rooms",
             "elements", "loose_meshes", "undrawn")
    for name in lists:
        assert model[name] == [], (name, model[name])
    assert not (out / "self-test-convert.json.part").exists()
    print(f"convert: {target.stat().st_size} bytes, {len(lists)} empty lists")
    for why, arguments, code in (
        ("missing input", [str(out / "no-such-file.rvt"), str(target)], 1),
        ("not a compound file", [str(not_revit), str(target)], 1),
        ("output is a folder", [str(sample), str(out)], 1),
        ("one argument", [str(sample)], 2),
    ):
        refused = subprocess.run([str(SERVER), "convert", *arguments], capture_output=True, text=True)
        assert refused.returncode == code and refused.stderr.startswith("rvt-port: "), (why, refused)
        assert refused.stderr.count("\n") == 1, (why, refused)
        print(f"  convert refused ({why}): {refused.stderr.strip()}")
    version = subprocess.run([str(SERVER), "--version"], capture_output=True, text=True)
    assert version.returncode == 0 and " convert-format 1 " in version.stdout, version


def show(port: Port, path: Path, out: Path):
    started = time.monotonic()
    opened = port.result("open", path=str(path))
    handle, summary = opened["handle"], opened["summary"]
    print(f"opened in {time.monotonic() - started:.2f} s: Revit {summary['version']}, {summary['bits']} bit, "
          f"{summary['element_count']} elements, {summary['class_count']} classes, "
          f"object records: {summary['has_object_records']}")
    print("levels:", ", ".join(f"{l['name']} {l['elevation_ft'] * 0.3048:.3f} m" for l in summary["levels"]) or "none")
    print("largest categories:", ", ".join(f"{c['category']}: {c['count']}" for c in summary["categories"][:8]))

    walls = port.result("elements", handle=handle, category=-2000011, limit=5)
    print(f"walls (category -2000011): {walls['total']}")
    for item in walls["items"]:
        print("  ", json.dumps(item))
    if walls["items"] and summary["has_object_records"]:
        first = walls["items"][0]["id"]
        params = port.result("params", handle=handle, id=first)
        print(f"parameters of element {first} ({params['class']}): {len(params['params'])}")
        for row in params["params"][:8]:
            print("  ", json.dumps(row, ensure_ascii=False))
        answer = port.ask("triangles", handle=handle, id=first)
        print(f"triangles of element {first}:", answer["result"]["count"] if answer["ok"] else answer["error"])
    typed = port.result("typed", handle=handle, kind="walls", limit=2)
    print(f"typed walls: {typed['total']}")
    for item in typed["items"]:
        print("  ", json.dumps(item)[:400])
    if summary["has_object_records"]:
        grids = port.result("grids", handle=handle)
        print(f"grids: {len(grids)}", json.dumps(grids[:3], ensure_ascii=False))
        views = port.result("views", handle=handle, limit=0)
        print(f"model views: {views['total']}")
        schedules = port.result("schedules", handle=handle, limit=0)
        print(f"schedules: {schedules['total']}")

    scene = port.result("scene", handle=handle)
    print(f"scene: {len(scene['batches'])} batches, {sum(b['triangles'] for b in scene['batches'])} triangles, "
          f"bounds {scene['bounds_min']} .. {scene['bounds_max']} m")
    for batch in scene["batches"]:
        print(f"   {batch['name']}: {batch['triangles']} triangles, {batch['elements']} elements")

    answer = port.ask("export", handle=handle, format="ifc", out=str(out / "export.ifc"))
    print("export ifc:", "written" if answer["ok"] else answer["error"])
    for name in ("rvtm", "obj", "json"):
        done = port.result("export", handle=handle, format=name, out=str(out / f"export.{name}"), overwrite=True)
        print(f"export {name}: {done['bytes']} bytes -> {done['out']}")
    port.result("close", handle=handle)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", help="absolute path of a .rvt file")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--out", default=str(Path.home() / ".cache" / "obs-loop" / "rvt-port"))
    args = parser.parse_args()
    if not args.file and not args.self_test:
        parser.error("give a .rvt file or --self-test")
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if out == HERE or HERE in out.parents:
        sys.exit("the output folder must be outside the repository")
    process, number = start_server()
    try:
        port = Port(number)
        if args.self_test:
            self_test(port, out)
        if args.file:
            path = Path(args.file)
            if not path.is_absolute():
                sys.exit("the file path must be absolute")
            show(port, path, out)
    finally:
        stop_server(process, number)
    return 0


if __name__ == "__main__":
    sys.exit(main())
