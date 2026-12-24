#!/usr/bin/env python3
# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Export a Revit project through a local RvtIO CLI and verify the IFC geometry."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def reader_command(name):
    if name.lower().endswith(".dll"):
        dll = Path(name).resolve()
        dotnet = shutil.which("dotnet")
        if not dll.is_file() or not dotnet:
            raise ValueError("Provide the RvtIO CLI DLL and install its .NET runtime")
        return [dotnet, str(dll)]
    program = shutil.which(name)
    if not program or Path(program).suffix.lower() in (".cmd", ".bat"):
        raise ValueError("Install rvtio on PATH or pass --reader PATH to its executable or DLL")
    return [str(Path(program).resolve())]


def inspect_ifc(path, schema):
    import ifcopenshell
    import ifcopenshell.geom

    model = ifcopenshell.open(str(path))
    if model.schema != schema or not model.by_type("IfcProject"):
        raise ValueError("Expected an IFC project with schema " + schema)
    settings = ifcopenshell.geom.settings()
    visible = missing = 0
    for element in model.by_type("IfcElement"):
        # Assemblies may rely on the representations of their parts.
        if not element.Representation:
            missing += 1
            continue
        shape = ifcopenshell.geom.create_shape(settings, element)
        if not shape or not shape.geometry.verts or not shape.geometry.faces:
            raise ValueError(f"No usable geometry for {element.GlobalId}")
        visible += 1
    if not visible:
        raise ValueError("No elements with usable geometry. Check Revit version and export settings.")
    return visible, missing


def publish(result, target):
    # Publish atomically on filesystems supporting hard links. Some
    # removable drives and network shares only support exclusive creation.
    try:
        os.link(result, target)
        return
    except FileExistsError:
        raise
    except OSError:
        pass
    with result.open("rb") as source:
        output = target.open("xb")
        try:
            with output:
                shutil.copyfileobj(source, output)
        except OSError:
            target.unlink(missing_ok=True)
            raise


def convert(source, target, reader, schema, config):
    # Keep side files and partial writes out of the user's model folder.
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        result = Path(folder) / "export.ifc"
        command = [*reader, str(source), str(result), "--ifc-schema", schema.lower()]
        if config:
            command.extend(["--ifc-config", str(config)])
        with tempfile.TemporaryFile() as log:
            try:
                subprocess.run(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                               check=True, timeout=1800)
            except subprocess.CalledProcessError as exc:
                log.seek(max(0, log.tell() - 512))
                detail = log.read().decode("utf-8", errors="replace").strip().splitlines()
                reason = detail[-1] if detail else "check the input and settings"
                raise ValueError(f"RvtIO exited with code {exc.returncode}. {reason}") from exc
        if not result.is_file():
            raise ValueError("RvtIO produced no IFC file")
        counts = inspect_ifc(result, schema)
        publish(result, target)
        return counts


def main(args):
    def report(code, message, **data):
        if "--json" in args:
            print(json.dumps({"ok": code == 0, "message": message, **data}))
        else:
            print(message, file=sys.stderr if code else sys.stdout)
        return code

    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--reader", default="rvtio", help="RvtIO executable or CLI DLL")
    parser.add_argument("--schema", choices=("IFC2X3", "IFC4"), default="IFC4", type=str.upper)
    parser.add_argument("--config", type=Path, help="RvtIO JSON settings")
    parser.add_argument("--json", action="store_true")
    try:
        options = parser.parse_args(args)
        source = options.source.absolute()
        target = options.target.absolute()
        if source.suffix.lower() != ".rvt" or target.suffix.lower() != ".ifc":
            raise ValueError("Expected an .rvt input and a new .ifc file")
        if options.config:
            options.config = options.config.resolve()
            settings = json.loads(options.config.read_text(encoding="utf-8-sig"))
            if not isinstance(settings, dict):
                raise ValueError("Expected a JSON object in --config")
    except (ValueError, OSError) as exc:
        return report(2, str(exc))

    if not source.is_file():
        return report(3, "Input file not found")
    if os.path.lexists(target) or not target.parent.is_dir():
        return report(4, "Choose a new output file in an existing directory")
    try:
        reader = reader_command(options.reader)
        visible, missing = convert(source, target, reader, options.schema, options.config)
    except ImportError:
        return report(3, "Install IfcOpenShell for this Python interpreter to check the IFC")
    except subprocess.TimeoutExpired:
        return report(3, "RvtIO exceeded 30 minutes")
    except (ValueError, RuntimeError) as exc:
        return report(3, str(exc))
    except OSError as exc:
        return report(4, str(exc))
    return report(0, f"{options.schema} exported. {visible} elements with geometry, "
                     f"{missing} without their own representation.",
                  schema=options.schema, with_geometry=visible, without_representation=missing)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
