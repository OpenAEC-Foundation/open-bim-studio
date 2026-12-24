# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Launcher and per-tool switches, using only private temporary directories."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import open_bim_studio_mcp as mcp


class AgentChoiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = self.root / "bim" / "agents.json"
        self.launcher = self.root / "launcher" / "agents.json"
        self.app.parent.mkdir()
        self.launcher.parent.mkdir()
        self.program = self.root / "launcher-program"
        self.program.touch()
        self.settings_root = mcp.agent_settings_root
        choice = patch.object(mcp, "agent_settings_root", return_value=self.root)
        choice.start()
        self.addCleanup(choice.stop)
        self.editor = mcp.Modeller()
        self.calls = []
        self.editor.request = self.record
        self.command = {"command": "document.inspect"}

    def record(self, verb, *args, timeout=None):
        self.calls.append(verb)
        return {"ok": True}

    def run_one(self):
        return mcp.run_commands(self.editor, [self.command])

    def set_launcher(self, apps):
        self.launcher.write_text(json.dumps({"version": 1, "launcher": str(self.program),
                                             "apps": apps}), encoding="utf-8")

    def folders(self):
        return mcp.run_commands(self.editor, [{"command": "app.folders"}])

    def legacy(self, name, **parameters):
        response = mcp.handle({"id": 29, "method": "tools/call",
                               "params": {"name": name, "arguments": parameters}}, self.editor)
        return response["result"].get("isError", False)

    def test_folder_command_is_read_only_and_respects_the_current_launcher(self):
        empty = dict(readFolder="", writeFolder="")
        self.assertEqual(self.folders()["results"], [empty])
        self.app.write_text(json.dumps({"allow": True, "readFolder": str(self.root)}))
        self.assertEqual(self.folders()["results"], [dict(empty, readFolder=str(self.root.resolve()))])
        self.set_launcher({"bim": {"allow": True, "writeFolder": str(self.program.parent)}})
        current = self.launcher.read_bytes()
        expected = dict(empty, writeFolder=str(self.root.resolve()))
        self.assertEqual(self.folders()["results"], [expected])
        self.assertEqual(self.launcher.read_bytes(), current)
        self.set_launcher({"bim": {"allow": False}})
        self.assertIn("disabled", self.folders()["error"])
        self.assertEqual(self.calls, [])

    def test_configured_save_requires_an_explicit_workspace_target(self):
        workspace = self.root / "model space"
        workspace.mkdir()
        sibling = self.root / "model space backup"
        sibling.mkdir()
        self.app.write_text(json.dumps({"allow": True, "readFolder": str(sibling),
                                        "writeFolder": str(workspace)}))
        for path in ("", "untitled.ifcx", str(sibling / "elsewhere.ifcx"),
                     str(workspace / ".." / "escape.ifcx"), str(workspace / "unknown" / "x.ifcx")):
            with self.subTest(path=path):
                self.assertTrue(self.legacy("save", path=path))
        self.assertEqual(self.calls, [])
        sub = workspace / "A"
        sub.mkdir()
        allowed = sub / "house.IFCX"
        self.assertFalse(self.legacy("save", path=str(allowed)))
        self.assertFalse(self.legacy("save", path=str(sub / "plan.ifcxb")))
        self.set_launcher({"bim": {"allow": True, "readFolder": str(workspace)}})
        self.assertTrue(self.legacy("save", path=str(allowed)))
        self.assertEqual(self.calls, ["save", "save"])

    def test_empty_invalid_or_missing_grants_never_become_the_current_folder(self):
        for value in ("", ".", "relative", str(self.program), str(self.root / "absent")):
            with self.subTest(folder=value):
                self.app.write_text(json.dumps({"allow": True, "writeFolder": value}))
                self.assertTrue(self.legacy("save", path=str(self.root / "result.ifcx")))
                self.assertEqual(self.folders()["results"][0]["writeFolder"], "")
        self.assertEqual(self.calls, [])

    def test_screenshot_output_respects_workspace_and_preserves_other_files(self):
        workspace = self.root / "out"
        workspace.mkdir()
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(workspace)}))
        protected = workspace / "data.ifcx"
        protected.write_bytes(b"untouched")
        outside = self.root / "image.png"
        with patch.object(self.editor, "screenshot", return_value=b"png") as capture:
            self.assertTrue(self.legacy("screenshot", save_to=str(outside)))
            self.assertTrue(self.legacy("screenshot", save_to=str(protected)))
            capture.assert_not_called()
            self.assertFalse(self.legacy("screenshot", save_to=str(workspace / "image.png")))
            self.assertFalse(self.legacy("screenshot"))
        self.assertEqual((workspace / "image.png").read_bytes(), b"png")
        self.assertEqual(protected.read_bytes(), b"untouched")
        self.assertFalse(outside.exists())

    def test_cli_reports_workspace_without_starting_an_editor(self):
        import subprocess
        import sys
        env = dict(os.environ, HOME=str(self.root), XDG_CONFIG_HOME=str(self.root),
                   APPDATA=str(self.root), OPEN_BIM_STUDIO_BINARY=str(self.root / "absent"))
        settings = self.settings_root(environment=env) / "bim" / "agents.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps({"allow": True, "readFolder": str(self.root)}))
        cli = Path(__file__).with_name("bim-cli")
        answer = subprocess.run([sys.executable, "-B", cli, "run"], check=True, text=True,
                                input='{"commands":[{"command":"app.folders"}]}',
                                capture_output=True, env=env, timeout=10)
        self.assertEqual(json.loads(answer.stdout)["results"],
                         [{"readFolder": str(self.root.resolve()), "writeFolder": ""}])

    def test_write_revocation_during_screenshot_prevents_saving(self):
        image = self.root / "shot.png"
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(self.root)}))

        def capture(_whole):
            self.set_launcher({"bim": {"allow": True, "writeFolder": ""}})
            return b"png"

        with patch.object(self.editor, "screenshot", side_effect=capture):
            self.assertTrue(self.legacy("screenshot", save_to=str(image)))
        self.assertFalse(image.exists())

    @unittest.skipUnless(os.name == "nt", "Windows path rules")
    def test_device_names_and_streams_are_not_destination_files(self):
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(self.root)}))
        for filename in ("NUL.ifcx", "report.txt:hidden.ifcx", "COM1.ifcxb"):
            self.assertTrue(self.legacy("save", path=str(self.root / filename)))
        self.assertEqual(self.calls, [])

    def test_existing_link_to_another_file_cannot_be_a_save_target(self):
        workspace = self.root / "out"
        workspace.mkdir()
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(workspace)}))
        original = self.root / "project.ifcx"
        original.touch()
        linked = workspace / "linked.ifcx"
        try:
            os.link(original, linked)
        except OSError:
            self.skipTest("hard links unavailable in test directory")
        self.assertTrue(self.legacy("save", path=str(linked)))
        self.assertEqual(self.calls, [])

    def test_file_open_requires_a_fresh_private_session_and_an_authorized_regular_ifcx(self):
        grant = self.root / "input"
        grant.mkdir()
        target = grant / "project.ifcx"
        target.write_bytes(b"source")
        private = mcp.ModelSession()
        self.addCleanup(private.close)

        def attempt(path, session=private):
            command = {"command": "file.open", "params": {"path": str(path)}}
            self.assertIn("error", mcp.run_commands(session, [command]))

        with patch.object(mcp.ModelSession, "request") as native:
            attempt(target)
            self.app.write_text(json.dumps({"allow": True, "writeFolder": str(grant)}))
            attempt(target)
            self.app.write_text(json.dumps({"allow": True, "readFolder": str(grant)}))
            attempt(target, self.editor)
            outside = self.root / "external.ifcx"
            outside.write_bytes(b"other document")
            for path in (outside, grant / ".." / outside.name, "project.ifcx", grant / "missing.ifcx"):
                attempt(path)
            for ext in (".bim", ".rvt", ".ifcxb"):
                path = target.with_suffix(ext)
                path.write_bytes(b"not IFCX")
                attempt(path)
            (grant / "folder.ifcx").mkdir()
            attempt(grant / "folder.ifcx")
            link = grant / "linked.ifcx"
            try:
                os.link(outside, link)
            except OSError:
                pass
            else:
                attempt(link)
            native.assert_not_called()
        self.assertIsNone(private.process)
        self.assertEqual(target.read_bytes(), b"source")

    def test_file_open_rechecks_the_read_grant_after_copying(self):
        source = self.root / "source.ifcx"
        source.write_bytes(b"test model")
        self.app.write_text(json.dumps({"allow": True, "readFolder": str(self.root)}))
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        copy = mcp.shutil.copyfileobj

        def revoke(stream, output):
            copy(stream, output)
            self.set_launcher({"bim": {"allow": True, "readFolder": str(self.launcher.parent)}})

        command = {"command": "file.open", "params": {"path": str(source)}}
        with patch.object(mcp.shutil, "copyfileobj", side_effect=revoke), patch.object(
                mcp.ModelSession, "request") as native:
            self.assertIn("error", mcp.run_commands(private, [command]))
            native.assert_not_called()
        self.assertIsNone(private.process)
        self.assertEqual(source.read_bytes(), b"test model")

    def test_file_open_discards_candidate_if_permission_is_revoked(self):
        source = self.root / "source.ifcx"
        source.write_bytes(b"test model")
        self.app.write_text(json.dumps({"allow": True, "readFolder": str(self.root)}))
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        selected = []

        def revoke(verb, path, *, timeout):
            self.assertEqual(verb, "ifcxopen")
            self.assertNotEqual(path, source)
            self.assertEqual(Path(path).read_bytes(), source.read_bytes())
            selected.append(Path(path))
            self.set_launcher({"bim": {"allow": True, "readFolder": ""}})
            return {"ok": True, "opened": True}

        command = {"command": "file.open", "params": {"path": str(source)}}
        with patch.object(mcp.ModelSession, "request", side_effect=revoke):
            self.assertIn("error", mcp.run_commands(private, [command]))
        self.assertEqual(len(selected), 1)
        self.assertFalse(selected[0].exists())
        self.assertIsNone(private.process)
        self.assertEqual(source.read_bytes(), b"test model")

    def test_file_save_only_uses_a_granted_private_session(self):
        target = self.root / "result.ifcx"
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        request = {"command": "file.save", "params": {"path": str(target)}}
        with patch.object(private, "request") as native:
            self.assertIn("error", mcp.run_commands(private, [request]))
            self.app.write_text(json.dumps({"allow": True, "readFolder": str(self.root)}))
            self.assertIn("error", mcp.run_commands(private, [request]))
            self.app.write_text(json.dumps({"allow": True, "writeFolder": str(self.root)}))
            self.assertIn("error", mcp.run_commands(self.editor, [request]))
            for path in ["relative.ifcx", str(self.root / "plan.ifcxb"), str(self.root / "test.bim"),
                         str(self.root.parent / "outside.ifcx"), str(self.app)]:
                with self.subTest(path=path):
                    bad = {"command": "file.save", "params": {"path": path}}
                    self.assertIn("error", mcp.run_commands(private, [bad]))
            target.write_bytes(b"untouched")
            self.assertIn("error", mcp.run_commands(private, [request]))
            self.assertEqual(target.read_bytes(), b"untouched")
            native.assert_not_called()
        self.assertEqual(self.calls, [])

    @unittest.skipUnless(os.name == "nt", "Windows native file name handling")
    def test_file_save_keeps_non_ascii_paths_out_of_native_windows_calls(self):
        grant = self.root / "caf\u00e9"
        grant.mkdir()
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(self.root)}))
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        def stage(verb, path, timeout):
            self.assertEqual(verb, "ifcxcopy")
            self.assertTrue(str(path).isascii())
            Path(path).write_bytes(b"untouched editor output")
            return {"ok": True, "copy": True}

        with patch.object(private, "request", side_effect=stage):
            for path in (self.root / "m\u00fcr.ifcx", grant / "wall.ifcx", grant / "\u6771\u4eac.ifcx"):
                with self.subTest(path=path):
                    command = {"command": "file.save", "params": {"path": str(path)}}
                    result = mcp.run_commands(private, [command])
                    self.assertNotIn("error", result)
                    self.assertEqual(path.read_bytes(), b"untouched editor output")
                    self.assertEqual(list(path.parent.glob(".studio-*")), [])

        def revoke(*args, **kwargs):
            result = stage(*args, **kwargs)
            self.app.write_text('{"allow":false}')
            return result

        target = grant / "other.ifcx"
        with patch.object(private, "request", side_effect=revoke):
            result = mcp.run_commands(private, [{"command":"file.save","params":{"path":str(target)}}])
            self.assertIn("error", result)
            self.assertFalse(target.exists())
            self.assertEqual(list(grant.glob(".studio-*")), [])

    def test_file_save_rechecks_staging_before_calling_the_editor(self):
        grant = self.root / "allowed"
        grant.mkdir()
        target = grant / "result.ifcx"
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        command = {"command": "file.save", "params": {"path": str(target)}}
        create = tempfile.TemporaryDirectory

        def stage_directory(*, prefix, dir):
            if redirect:
                return create(prefix=prefix, dir=self.root)
            self.set_launcher({"bim": {"allow": True, "writeFolder": str(self.launcher.parent)}})
            return create(prefix=prefix, dir=dir)

        for redirect in (False, True):
            with self.subTest(redirect=redirect):
                self.set_launcher({"bim": {"allow": True, "writeFolder": str(grant)}})
                with patch.object(private, "request") as native, patch.object(
                        tempfile, "TemporaryDirectory", side_effect=stage_directory):
                    self.assertIn("error", mcp.run_commands(private, [command]))
                    native.assert_not_called()
        self.assertEqual(list(grant.iterdir()), [])

    def test_file_save_checks_the_final_destination_and_current_grant(self):
        target = self.root / "result.ifcx"
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        command = {"command": "file.save", "params": {"path": str(target)}}
        self.app.write_text(json.dumps({"allow": True, "writeFolder": str(self.root)}))
        with patch.object(private, "request", return_value={"ok": True}):
            self.assertIn("error", mcp.run_commands(private, [command]))
            self.assertFalse(target.exists())

        def stage(verb, path, *, timeout):
            self.assertEqual(verb, "ifcxcopy")
            self.assertEqual(Path(path).parent.parent, self.root.resolve())
            self.assertEqual(Path(path).name, target.name)
            Path(path).write_bytes(b"editor output")
            return {"ok": True, "copy": True}

        def revoke(*args, **kwargs):
            result = stage(*args, **kwargs)
            self.set_launcher({"bim": {"allow": True, "writeFolder": ""}})
            return result

        def race(*args, **kwargs):
            result = stage(*args, **kwargs)
            target.write_bytes(b"somebody else's data")
            return result

        with patch.object(private, "request", side_effect=revoke):
            self.assertIn("error", mcp.run_commands(private, [command]))
            self.assertFalse(target.exists())
        self.set_launcher({"bim": {"allow": True, "writeFolder": str(self.root)}})
        with patch.object(private, "request", side_effect=race):
            self.assertIn("error", mcp.run_commands(private, [command]))
            self.assertEqual(target.read_bytes(), b"somebody else's data")
        target.unlink()
        with patch.object(private, "request", side_effect=stage):
            result = mcp.run_commands(private, [command])
            self.assertEqual(result["results"], [{"ok": True, "path": str(target.resolve())}])
            self.assertEqual(target.read_bytes(), b"editor output")
        self.assertEqual(list(self.root.glob(".studio-*")), [])

    def test_platform_paths_match_the_shared_app_directory(self):
        settings_root = self.settings_root
        self.assertEqual(settings_root("win32", {"APPDATA": str(self.root)}), self.root / "OpenAEC")
        self.assertEqual(settings_root("darwin", {"HOME": str(self.root)}),
                         self.root / "Library/Application Support/OpenAEC")
        self.assertEqual(settings_root("linux", {"XDG_CONFIG_HOME": str(self.root)}), self.root / "openaec")
        self.assertEqual(settings_root("linux", {"HOME": str(self.root)}), self.root / ".config/openaec")

    def test_launcher_overrides_app_and_never_rewrites_it(self):
        self.assertNotIn("error", self.run_one())
        self.app.write_text('{"allow":false}')
        self.assertIn("error", self.run_one())
        self.set_launcher({"other": {"allow": True}})
        self.assertIn("error", self.run_one())
        self.set_launcher({"bim": {"allow": True, "whenAppClosed": "headless"}})
        before = self.launcher.read_bytes()
        self.assertNotIn("error", self.run_one())
        self.assertEqual(before, self.launcher.read_bytes())
        self.assertEqual(self.app.read_text(), '{"allow":false}')
        self.assertEqual(self.calls, ["state", "state"])

    def test_expiry_requires_both_age_and_a_missing_launcher(self):
        self.set_launcher({"bim": {"allow": False}})
        old = time.time() - 700
        os.utime(self.launcher, (old, old))
        self.assertIn("error", self.run_one())
        self.program.unlink()
        self.assertNotIn("error", self.run_one())
        self.set_launcher({"bim": {"allow": False}})
        self.assertIn("error", self.run_one())

    def test_disabled_or_malformed_settings_prevent_execution(self):
        for content in ('null', '{', '{"allow":"false"}', '{}', '{"allow":true,"whenAppClosed":3}',
                        '{"allow":false,"allow":true}', '{"allow":true,"readFolder":[]}'):
            self.app.write_text(content)
            self.assertIn("error", self.run_one(), content)
        self.app.unlink()
        for content in ('{', '{"version":2}', '{"version":1,"apps":{},"launcher":""}'):
            self.launcher.write_text(content)
            self.assertIn("error", self.run_one())
        self.set_launcher({"bim": {"allow": False}})
        for name in ("state", "bim_command_search", "bim_command_run"):
            answer = mcp.handle({"id": 1, "method": "tools/call",
                                 "params": {"name": name, "arguments": {}}}, self.editor)
            self.assertTrue(answer["result"]["isError"])
            self.assertIn("disabled", answer["result"]["content"][0]["text"])
        resource = mcp.handle({"id": 2, "method": "resources/read",
                               "params": {"uri": "bim://document/elements"}}, self.editor)
        self.assertIn("disabled", resource["error"]["message"])
        self.assertTrue(mcp.command_catalog(launcher=True)["commands"])
        self.assertEqual(self.calls, [])

    def test_revocation_is_observed_between_commands_in_one_batch(self):
        def revoke(verb):
            self.set_launcher({"bim": {"allow": False}})
            return self.record(verb)
        self.editor.request = revoke
        result = mcp.run_commands(self.editor, [self.command, self.command])
        self.assertIn("disabled", result["error"])
        self.assertEqual(self.calls, ["state"])
        self.assertEqual(len(result["results"]), 1)

    def test_manual_launch_policy_cannot_be_bypassed_by_a_legacy_tool(self):
        self.set_launcher({"bim": {"allow": True, "whenAppClosed": "error"}})
        with patch.object(self.editor, "launch", return_value={}) as launch:
            result = mcp.handle({"id": 8, "method": "tools/call",
                                 "params": {"name": "launch", "arguments": {}}}, self.editor)
            launch.assert_not_called()
            self.assertTrue(result["result"]["isError"])
            self.set_launcher({"bim": {"allow": True, "whenAppClosed": "headless"}})
            result = mcp.handle({"id": 9, "method": "tools/call",
                                 "params": {"name": "launch", "arguments": {}}}, self.editor)
            launch.assert_not_called()
            self.assertTrue(result["result"]["isError"])

    def test_closed_app_choice_prevents_starting_a_private_mcp_session(self):
        self.set_launcher({"bim": {"allow": True, "whenAppClosed": "error"}})
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        self.assertIn("open", mcp.run_commands(private, [self.command])["error"].lower())
        self.assertIsNone(private.process)
        self.assertNotIn("error", self.run_one())
