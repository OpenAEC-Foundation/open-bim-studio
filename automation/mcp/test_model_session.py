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

    def test_run_rejects_non_supporting_binary_without_launch(self):
        import os
        cli = Path(__file__).with_name("bim-cli")
        result = subprocess.run([sys.executable, "-B", cli, "run"], capture_output=True,
                                env={**os.environ, "OPEN_BIM_STUDIO_BINARY": sys.executable},
                                input=b'{"commands":[{"command":"document.inspect"}]}', timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--model-stdio", json.loads(result.stdout)["error"])
