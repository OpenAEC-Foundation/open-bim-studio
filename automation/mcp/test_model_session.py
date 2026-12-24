# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Exercise the pipe transport with a local stand-in, without a display."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import open_bim_studio_mcp as mcp


# Use a single request counter to detect an unexpected fresh session.
PEER = r"""
import json, sys, time
seq = 0
while True:
    data = bytearray()
    while True:
        byte = sys.stdin.buffer.read(1)
        if not byte: sys.exit(0)
        if byte == b"\0": break
        data.extend(byte)
    seq += 1
    _, verb, *params = data.decode().splitlines()
    if verb == 'stuck': time.sleep(20)
    if verb == 'stop': sys.exit(1)
    if verb == 'garbled': print('???', flush=True); continue
    print(json.dumps(dict(ok=verb!='refuse',error='refused',seq=seq,verb=verb,params=params)),flush=True)
"""


class ModelSessionTests(unittest.TestCase):
    def session(self):
        session = mcp.ModelSession([sys.executable, "-B", "-c", PEER])
        self.addCleanup(session.close)
        return session

    def test_batch_and_separate_requests_share_one_editor(self):
        session = self.session()
        result = mcp.run_commands(session, [{"command": "document.inspect"},
                                             {"command": "document.elements"}])
        self.assertEqual([r["verb"] for r in result["results"]], ["state", "elements"])
        response = session.request("schedule", "SELECT 'één'")
        self.assertEqual(response["seq"], 3)
        self.assertEqual(response["params"], ["SELECT 'één'"])
        with self.assertRaisesRegex(mcp.ToolError, "refused"):
            session.request("refuse")
        self.assertEqual(session.request("state")["seq"], 5)
        session.close()
        self.assertIsNotNone(session.process.poll())

    def test_screen_action_refused_before_any_edit(self):
        session = self.session()
        with self.assertRaisesRegex(ValueError, "app.screenshot.*--app"):
            mcp.run_commands(session, [{"command": "document.undo"}, {"command": "app.screenshot"}])
        self.assertIsNone(session.process)
        for text in ("bad\nline", "bad\rline", "bad\0line", "\x1a", "x" * 2**21):
            with self.assertRaises(mcp.ToolError):
                session.request("grid", text)
        self.assertIsNone(session.process)

    def test_transport_failure_cannot_silently_discard_the_session(self):
        for verb in ("stop", "garbled", "stuck"):
            session = self.session()
            with self.assertRaises(mcp.ToolError):
                session.request(verb, timeout=0.5)
            with self.assertRaisesRegex(mcp.ToolError, "closed"):
                session.request("state")
            self.assertIsNotNone(session.process.poll())

    def test_native_session_cannot_acknowledge_a_deferred_window_save(self):
        import os
        import tempfile
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        with tempfile.TemporaryDirectory() as work:
            existing = Path(work) / "existing.ifcx"
            absent = Path(work) / "new.ifcxb"
            existing.write_bytes(b"keep this document")
            session = mcp.ModelSession()
            self.addCleanup(session.close)
            session.request("wall", 0, 0, 5, 0)
            for verb, args in [("save", ()), ("save", (existing,)), ("SaVe", (absent,))]:
                with self.subTest(verb=verb, args=args), self.assertRaisesRegex(mcp.ToolError, "save"):
                    session.request(verb, *args)
            self.assertEqual(existing.read_bytes(), b"keep this document")
            self.assertFalse(absent.exists())
            self.assertEqual(session.request("state")["walls"], 1)
            session.request("undo")
            self.assertEqual(session.request("state")["walls"], 0)

    def test_native_session_saves_a_new_ifcx_with_explicit_folder_permission(self):
        import os
        import tempfile
        from unittest.mock import patch
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            first = folder / "first copy.ifcx"
            second = folder / "second.ifcx"
            session = mcp.ModelSession()
            self.addCleanup(session.close)
            wall = {"command": "wall.create", "params": {"x1": 0, "y1": 0, "x2": 5, "y2": 0}}
            save = {"command": "file.save", "params": {"path": str(first)}}
            with patch.object(mcp, "agent_choice", return_value={"allow": True, "writeFolder": str(folder)}):
                with patch.object(os, "link", side_effect=OSError("hard links unsupported")):
                    failed = mcp.run_commands(session, [wall, save])
                    self.assertIn("error", failed)
                    self.assertEqual(list(folder.iterdir()), [])
                self.assertEqual(session.request("state")["walls"], 1)
                result = mcp.run_commands(session, [save])
                self.assertNotIn("error", result)
                self.assertEqual(result["results"][0]["path"], str(first))
                original = first.read_bytes()
                structure = json.loads(original)
                header = structure["header"]
                self.assertTrue(header["openaecSchema"])
                self.assertTrue(any(f"/v{header['openaecSchema']}/openaec.ifcx" in item["uri"]
                                    for item in structure["imports"]))
                self.assertIn("error", mcp.run_commands(session, [save]))
                session.request("undo")
                self.assertEqual(session.request("state")["walls"], 0)
                save["params"]["path"] = str(second)
                self.assertNotIn("error", mcp.run_commands(session, [save]))
                self.assertNotEqual(first.read_bytes(), second.read_bytes())
                self.assertEqual(first.read_bytes(), original)
                self.assertEqual(set(folder.iterdir()), {first, second})
                session.request("redo")
                self.assertEqual(session.request("state")["walls"], 1)

    def test_native_file_open_is_lossless_and_never_replaces_a_live_session(self):
        import os
        import tempfile
        from unittest.mock import patch
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")

        def fresh_session():
            session = mcp.ModelSession()
            self.addCleanup(session.close)
            return session

        def file_command(action, path):
            return {"command": "file." + action, "params": {"path": str(path)}}

        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            project = folder / "source.ifcx"
            copy = folder / "copy.ifcx"
            edited = folder / "edited.ifcx"
            broken = folder / "invalid.ifcx"
            scratch = folder / "other.ifcx.saving-123456789"
            grant = {"allow": True, "readFolder": str(folder), "writeFolder": str(folder)}
            wall = {"command": "wall.create", "params": {"x1": 0, "y1": 0, "x2": 5, "y2": 0}}
            load = file_command("open", project)
            with patch.object(mcp, "agent_choice", return_value=grant):
                first = fresh_session()
                self.assertNotIn("error", mcp.run_commands(first, [wall, file_command("save", project)]))
                document = json.loads(project.read_bytes())
                current = document["header"]["openaecSchema"]
                document["header"]["externalForTest"] = "untouched extension"
                original = (json.dumps(document, indent=2).replace(current, "2026.48.0") + "\n").encode()
                project.write_bytes(original)
                scratch.write_bytes(b"never remove this file")
                second = fresh_session()
                import gzip
                for bad in (b"bim 1\n", b'{"data":[]}', original[:-10], original + b"bad", gzip.compress(original)):
                    broken.write_bytes(bad)
                    self.assertIn("error", mcp.run_commands(second, [file_command("open", broken)]))
                    self.assertIsNone(second.process)
                    self.assertEqual(broken.read_bytes(), bad)
                opened = mcp.run_commands(second, [load, file_command("save", copy)])
                self.assertNotIn("error", opened)
                self.assertEqual(opened["results"][0]["path"], str(project))
                self.assertEqual(copy.read_bytes(), original)
                self.assertEqual(second.request("state")["walls"], 1)
                wall["params"].update(y1=2, y2=2)
                self.assertNotIn("error", mcp.run_commands(second, [wall]))
                self.assertIn("error", mcp.run_commands(second, [load]))
                self.assertEqual(second.request("state")["walls"], 2)
                with self.assertRaises(mcp.ToolError):
                    second.request("ifcxopen", project)
                self.assertEqual(second.request("state")["walls"], 2)
                self.assertNotIn("error", mcp.run_commands(second, [file_command("save", edited)]))
                updated = json.loads(edited.read_bytes())
                self.assertEqual(updated["header"]["externalForTest"], "untouched extension")
                self.assertEqual(updated["header"]["openaecSchema"], current)
                self.assertTrue(any(f"/v{current}/openaec.ifcx" in item["uri"] for item in updated["imports"]))
                third = fresh_session()
                self.assertNotIn("error", mcp.run_commands(third, [file_command("open", edited)]))
                self.assertEqual(third.request("state")["walls"], 2)
                self.assertEqual(project.read_bytes(), original)
                self.assertEqual(scratch.read_bytes(), b"never remove this file")
                self.assertEqual(set(folder.iterdir()), {project, copy, edited, broken, scratch})

    def test_run_rejects_non_supporting_binary_without_launch(self):
        import os
        cli = Path(__file__).with_name("bim-cli")
        result = subprocess.run([sys.executable, "-B", cli, "run"], capture_output=True,
                                env={**os.environ, "OPEN_BIM_STUDIO_BINARY": sys.executable},
                                input=b'{"commands":[{"command":"document.inspect"}]}', timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--model-stdio", json.loads(result.stdout)["error"])
