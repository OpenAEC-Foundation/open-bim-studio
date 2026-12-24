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

    def test_headless_selection_and_options_use_the_native_model(self):
        import os
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        session = mcp.ModelSession()
        self.addCleanup(session.close)

        def run(name, **params):
            result = mcp.run_commands(session, [{"command": name, "params": params}])
            self.assertNotIn("error", result)
            return result["results"][0]

        for y in (0, 2):
            run("wall.create", x1=0, y1=y, x2=5, y2=y)
        first, second = [wall["id"] for wall in run("document.elements")["walls"]]
        self.assertEqual(run("selection.set", id=first)["selectionId"], first)
        invalid = {"command": "selection.set", "params": {"id": second, "also": [999999]}}
        self.assertIn("error", mcp.run_commands(session, [invalid]))
        self.assertEqual(run("document.inspect")["selectionId"], first)
        self.assertTrue(run("ribbon.buttons")["buttons"])
        self.assertEqual(run("tool.options")["lengthUnit"], 2)
        self.assertIn(1, [row["code"] for row in run("selection.inspect")["rows"]])
        run("selection.property", code=1, value="2.8")
        self.assertEqual([wall["height"] for wall in run("document.elements")["walls"]], [2.8, 3])
        run("document.undo")
        self.assertEqual([wall["height"] for wall in run("document.elements")["walls"]], [3, 3])
        self.assertTrue(run("selection.set", id=first, also=[second])["ok"])

    def test_file_new_and_open_keep_edits_and_reject_failed_replacements(self):
        import os
        import tempfile
        from unittest.mock import patch
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        session = mcp.ModelSession()
        author = mcp.ModelSession()
        self.addCleanup(session.close)
        self.addCleanup(author.close)
        new = {"command": "file.new"}
        inspect = {"command": "document.inspect"}
        wall = {"command": "wall.create", "params": {"x1": 0, "y1": 0, "x2": 5, "y2": 0}}
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            project = folder / "original.ifcx"
            broken = folder / "broken.ifcx"
            grant = {"allow": True, "readFolder": str(folder), "writeFolder": str(folder)}
            save = {"command": "file.save", "params": {"path": str(project)}}
            load = {"command": "file.open", "params": {"path": str(project)}}
            bad = {"command": "file.open", "params": {"path": str(broken)}}
            with patch.object(mcp, "agent_choice", return_value=grant):
                self.assertNotIn("error", mcp.run_commands(author, [new, wall, save]))
                original = project.read_bytes()
                self.assertIn("error", mcp.run_commands(author, [new]))
                self.assertEqual(author.request("state")["walls"], 1)
                created = mcp.run_commands(session, [new, inspect])
                self.assertEqual(created["results"][0]["walls"], 0)
                self.assertEqual(created["results"][1]["walls"], 0)
                first_process = session.process
                self.assertNotIn("error", mcp.run_commands(session, [load]))
                self.assertIsNotNone(first_process.poll())
                self.assertEqual(session.request("state")["walls"], 1)
                loaded_process = session.process
                broken.write_bytes(b"damaged")
                self.assertIn("error", mcp.run_commands(session, [bad]))
                self.assertIs(session.process, loaded_process)
                with patch.object(mcp, "agent_choice", side_effect=[grant, {"allow": False}]):
                    self.assertIn("disabled", mcp.run_commands(session, [new])["error"])
                self.assertIs(session.process, loaded_process)
                with patch.object(session, "command", [sys.executable, "-B", "-c", "raise SystemExit(1)"]):
                    self.assertIn("error", mcp.run_commands(session, [new]))
                self.assertIs(session.process, loaded_process)
                self.assertEqual(session.request("state")["walls"], 1)
                self.assertNotIn("error", mcp.run_commands(session, [new, wall]))
                edited_process = session.process
                self.assertIsNotNone(loaded_process.poll())
                for action in (new, load):
                    self.assertIn("error", mcp.run_commands(session, [action]))
                    self.assertIs(session.process, edited_process)
                self.assertEqual(session.request("state")["walls"], 1)
                session.request("undo")
                self.assertIn("error", mcp.run_commands(session, [new]))
                session.request("redo")
                self.assertEqual(session.request("state")["walls"], 1)
                self.assertEqual(project.read_bytes(), original)
                self.assertEqual(set(folder.iterdir()), {project, broken})

    def test_file_new_never_replaces_a_window_or_bypasses_the_agent_switch(self):
        from unittest.mock import patch
        command = {"command": "file.new"}
        editor = mcp.ModelSession()
        self.addCleanup(editor.close)
        with patch.object(mcp, "agent_choice", return_value={"allow": True}):
            self.assertIn("error", mcp.run_commands(mcp.Modeller(), [command]))
            with self.assertRaisesRegex(ValueError, "Accepted parameters"):
                mcp.run_commands(editor, [{"command": "file.new", "params": {"force": True}}])
        with patch.object(mcp, "agent_choice", return_value={"allow": False}):
            self.assertIn("error", mcp.run_commands(editor, [command]))
        self.assertIsNone(editor.process)

    def test_native_preview_uses_the_current_plan_without_touching_history(self):
        import base64
        import os
        from xml.etree import ElementTree
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        session = mcp.ModelSession()
        self.addCleanup(session.close)

        def run(name, **params):
            result = mcp.run_commands(session, [{"command": name, "params": params}])
            self.assertNotIn("error", result)
            return result["results"][0]

        def plan():
            reply = run("document.preview")
            self.assertEqual(reply["mimeType"], "image/svg+xml")
            self.assertEqual(reply["storeyId"], run("document.inspect")["storeyId"])
            raw = base64.b64decode(reply["data"], validate=True)
            tree = ElementTree.fromstring(raw)
            self.assertEqual(tree.tag, "{http://www.w3.org/2000/svg}svg")
            return raw, tree.findall("{http://www.w3.org/2000/svg}path")

        self.assertEqual(plan()[1], [])
        run("file.new")
        run("floor.create", x1=0, y1=0, x2=6, y2=4)
        floor, paths = plan()
        self.assertTrue(paths)
        run("wall.create", x1=0, y1=0, x2=5, y2=0)
        state, elements = run("document.inspect"), run("document.elements")
        wall, paths = plan()
        self.assertNotEqual(wall, floor)
        self.assertTrue(paths)
        resource = mcp.handle({"id": 3, "method": "resources/read",
                               "params": {"uri": "bim://document/preview"}}, session)
        image, = resource["result"]["contents"]
        self.assertEqual(image["mimeType"], "image/svg+xml")
        self.assertEqual(base64.b64decode(image["blob"], validate=True), wall)
        self.assertEqual(run("document.inspect"), state)
        self.assertEqual(run("document.elements"), elements)
        run("document.undo")
        self.assertEqual(plan()[0], floor)
        run("document.redo")
        self.assertEqual(plan()[0], wall)

    def test_schedule_schema_matches_native_columns_without_changing_history(self):
        import os
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        session = mcp.ModelSession()
        self.addCleanup(session.close)

        def run(action, **params):
            result = mcp.run_commands(session, [{"command": action, "params": params}])
            self.assertNotIn("error", result)
            return result["results"][0]

        run("file.new")
        tables = run("schedule.schema")["tables"]
        self.assertFalse(session.has_edits)
        self.assertEqual(tables["walls"], ["id", "type", "level", "length", "height", "type_id", "level_id",
                                           "ifc_class", "thickness"])
        for name in ("walls", "slabs", "columns", "beams", "openings", "spaces"):
            self.assertTrue({"ifc_class", "level", "level_id"} <= set(tables[name]), name)
        for name in ("columns", "beams"):
            self.assertTrue({"type", "width", "depth", "material"} <= set(tables[name]), name)
        self.assertIn("net_area", tables["slabs"])
        self.assertIn("volume", tables["spaces"])
        self.assertIn("frame", tables["openings"])
        self.assertIn("element_id", tables["properties"])
        run("wall.create", x1=1, y1=2, x2=5, y2=2)
        run("floor.create", x1=0, y1=0, x2=5, y2=4)
        original = (run("document.inspect"), run("document.elements"))
        self.assertEqual(run("schedule.schema")["tables"], tables)
        for name, columns in tables.items():
            reply = run("schedule.query", sql=f"SELECT * FROM {name} LIMIT 1")
            self.assertEqual(reply["csv"].splitlines()[0].split(","), columns)
            if name in ("walls", "slabs"):
                self.assertEqual(reply["rows"], 1)
        totals = run("schedule.query",
                     sql="SELECT walls.ifc_class AS klasse, walls.thickness AS dikte, SUM(length) AS meters "
                         "FROM walls JOIN levels ON walls.level_id = levels.id "
                         "WHERE levels.ifc_class = 'IfcBuildingStorey' GROUP BY walls.ifc_class, walls.thickness")
        self.assertEqual(totals["csv"], "klasse,dikte,meters\nIfcWall,0.360,4.000\n")
        floors = run("schedule.query", sql='SELECT ifc_class, net_area AS "m²" FROM slabs '
                                          'WHERE type IS NULL AND type_id IS NULL')
        self.assertEqual(floors["csv"], "ifc_class,m²\nIfcSlab,20.000\n")
        self.assertEqual((run("document.inspect"), run("document.elements")), original)
        run("document.undo")
        self.assertEqual(run("schedule.schema", table="slabs")["tables"], {"slabs": tables["slabs"]})
        self.assertEqual(run("schedule.query", sql="SELECT * FROM slabs")["rows"], 0)
        run("document.redo")
        self.assertEqual(run("document.elements"), original[1])

    def test_ifc_export_uses_the_current_model_without_changing_history(self):
        import os
        if not os.environ.get("OPEN_BIM_STUDIO_BINARY"):
            self.skipTest("Set OPEN_BIM_STUDIO_BINARY to test the native --model-stdio session")
        session = mcp.ModelSession()
        self.addCleanup(session.close)

        def run(action, **params):
            result = mcp.run_commands(session, [{"command": action, "params": params}])
            self.assertNotIn("error", result)
            return result["results"][0]

        self.assertIn("IFCPROJECT(", run("ifc.export")["step"])
        run("file.new")
        run("wall.create", x1=1, y1=2, x2=5, y2=2)
        run("floor.create", x1=0, y1=0, x2=5, y2=4)
        original = (run("document.inspect"), run("document.elements"))
        for options, schema in [({}, "IFC4"), ({"schema": "IFC4.3"}, "IFC4X3_ADD2"),
                                ({"schema": "IFC4X3_ADD2"}, "IFC4X3_ADD2")]:
            with self.subTest(schema=options):
                result = run("ifc.export", **options)
                step = result["step"]
                self.assertEqual(result["schema"], schema)
                self.assertTrue(step.startswith("ISO-10303-21;"))
                self.assertIn(f"FILE_SCHEMA(('{schema}'));", step)
                self.assertRegex(step, r"=IFCWALL(?:STANDARDCASE)?\(")
                self.assertIn("=IFCSLAB(", step)
                self.assertTrue(step.rstrip().endswith("END-ISO-10303-21;"))
        self.assertEqual(original, (run("document.inspect"), run("document.elements")))
        with self.assertRaises(mcp.ToolError):
            session.request("ifcexport", "IFC2X3")
        run("document.undo")
        self.assertNotIn("=IFCSLAB(", run("ifc.export")["step"])
        run("document.redo")
        self.assertIn("=IFCSLAB(", run("ifc.export")["step"])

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
