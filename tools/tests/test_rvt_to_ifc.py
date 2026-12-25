# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Exercise the Revit CLI contract without downloading a reader or model."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "exchange/import/rvt_to_ifc.py"


class RevitExportTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("rvt_to_ifc", SCRIPT)
        self.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cli)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.source = self.work / "model & copy.RVT"
        self.source.write_bytes(b"source")
        self.target = self.work / "model.IFC"

    def failure(self, code, *args):
        p = subprocess.run([sys.executable, "-B", SCRIPT, *args, "--json"],
                           cwd=self.work, capture_output=True, timeout=15)
        self.assertEqual(p.returncode, code, p.stderr)
        reply = json.loads(p.stdout)
        self.assertFalse(reply["ok"])
        self.assertTrue(reply["message"])
        self.assertEqual(self.source.read_bytes(), b"source")

    def test_bad_arguments_are_machine_readable(self):
        self.failure(2)
        self.failure(2, self.source, self.source)
        self.failure(2, "wrong.dwg", self.target)
        self.failure(2, self.source, self.target, "--schema", "IFC1")
        self.failure(2, self.source, self.target, "--config", "missing.json")
        self.failure(3, "missing.rvt", self.target)
        self.failure(3, self.source, self.target, "--reader", self.work / "missing.dll")
        self.assertFalse(self.target.exists())

    def test_existing_destination_is_untouched(self):
        self.target.write_bytes(b"original")
        self.failure(4, self.source, self.target)
        self.assertEqual(self.target.read_bytes(), b"original")

    def test_failed_validation_never_publishes(self):
        def simulate(command, **kwargs):
            self.assertIn(str(self.source), command)
            self.assertIn("ifc4", command)
            self.assertFalse(kwargs.get("shell"))
            Path(command[command.index(str(self.source)) + 1]).write_bytes(b"empty model")
        with patch.object(self.cli.subprocess, "run", side_effect=simulate), \
             patch.object(self.cli, "inspect_ifc", side_effect=ValueError("no geometry")):
            with self.assertRaisesRegex(ValueError, "no geometry"):
                self.cli.convert(self.source, self.target, ["rvtio"], "IFC4", None)
        self.assertEqual(list(self.work.iterdir()), [self.source])

    def test_destination_created_during_validation_survives(self):
        def simulate(command, **kwargs):
            Path(command[command.index(str(self.source)) + 1]).write_bytes(b"new")
        def inspect(path, schema):
            self.target.write_bytes(b"other writer")
            return 1, 0
        with patch.object(self.cli.subprocess, "run", side_effect=simulate), \
             patch.object(self.cli, "inspect_ifc", side_effect=inspect):
            with self.assertRaises(FileExistsError):
                self.cli.convert(self.source, self.target, ["rvtio"], "IFC4", None)
        self.assertEqual(self.target.read_bytes(), b"other writer")

    def test_non_linking_filesystem_still_checks_exclusive_creation(self):
        result = self.work / "checked.ifc"
        result.write_bytes(b"checked")
        with patch.object(self.cli.os, "link", side_effect=OSError("no hard links")):
            self.cli.publish(result, self.target)
            self.assertEqual(self.target.read_bytes(), b"checked")
            self.target.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                self.cli.publish(result, self.target)
            self.assertEqual(self.target.read_bytes(), b"keep")

    def test_copy_error_removes_only_the_new_file(self):
        result = self.work / "checked.ifc"
        result.write_bytes(b"checked")
        with patch.object(self.cli.os, "link", side_effect=OSError("no hard links")), \
             patch.object(self.cli.shutil, "copyfileobj", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.cli.publish(result, self.target)
        self.assertFalse(self.target.exists())

    def test_installers_include_the_helper(self):
        for name in ("make-installer.sh", "make-windows-package.ps1"):
            self.assertIn(SCRIPT.name, (ROOT / "installer" / name).read_text(encoding="utf-8"))
        self.assertIn("('exchange/import', 'import', '*.py')",
                      (ROOT / "tools/portable_build.py").read_text(encoding="utf-8"))
