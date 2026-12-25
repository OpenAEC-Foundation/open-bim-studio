# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Exercise the installed command protocol in a disposable user profile."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import open_bim_studio_mcp as mcp


CLI = Path(__file__).with_name("bim-cli")


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.home = Path(private.name).resolve()
        self.env = dict(os.environ)
        for key in ("HOME", "USERPROFILE", "APPDATA", "XDG_CONFIG_HOME"):
            self.env[key] = str(self.home)
        for key in ("OPEN_BIM_STUDIO_API_FOLDER", "CLAUDECODE", "CODEX_THREAD_ID", "GEMINI_CLI",
                    "CODEX_CI", "CODEX_SANDBOX", "CURSOR_AGENT"):
            self.env.pop(key, None)

    def invoke(self, *args, status=0):
        done = subprocess.run([sys.executable, "-B", "-X", "utf8", CLI, *args], env=self.env,
                              input="", capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.returncode, status, done.stderr + done.stdout[:300])
        if status:
            self.assertTrue(done.stderr.strip())
        return done

    def test_command_names_match_launcher_and_screen_scope(self):
        names = self.invoke("commands").stdout.splitlines()
        catalog = json.loads(self.invoke("commands", "--json").stdout)["commands"]
        self.assertEqual(names, [entry["id"] for entry in catalog])
        self.assertIn("sheet.placeView", names)
        for name in names:
            self.assertRegex(name, r"^[a-z][a-zA-Z0-9]*\.[a-z][a-zA-Z0-9]*$")
        self.assertEqual({entry["id"] for entry in catalog if entry["needsApp"]}, set(mcp.SCREEN_COMMANDS))

    def test_old_sheet_command_is_still_accepted(self):
        args = {"sheet": "A-101", "view": "Ground floor", "x": 210, "y": 148}
        for alias in ("sheet.place_view", "sheet.placeView"):
            mcp.validate_commands([{"command": alias, "params": args}])
            self.assertEqual(mcp.command_catalog(alias)["commands"][0]["id"], "sheet.placeView")

    def test_validate_the_entire_command_line_before_starting_a_session(self):
        target = self.home / "unchanged.ifcx"
        for invalid in ("no.such", 'document.inspect={"oops":1}', "file.new=[]", "document.inspect={"):
            self.invoke("run", "--cmd", "document.inspect", "--cmd", invalid, "--out", target, status=2)
            self.assertFalse(target.exists())
        self.assertIn("window", self.invoke("run", "--cmd", "view.fit", status=1).stderr)

    def test_command_exit_and_read_or_write_locations(self):
        target = self.home / "new.ifcx"
        missing = self.home / "none.ifcx"
        self.invoke("run", "--in", missing, "--out", target, status=1)
        self.assertFalse(target.exists())
        self.invoke("run", "--cmd", "file.open=" + json.dumps({"path":str(missing)}), status=1)
        other = self.home / "other"
        other.mkdir()
        self.invoke("run", "--write-root", other, "--cmd", "document.inspect", "--out", target, status=1)
        self.assertFalse(target.exists())

    @unittest.skipUnless(os.environ.get("OPEN_BIM_STUDIO_BINARY"), "requires the native model driver")
    def test_run_creates_reopens_and_copies_without_replacing(self):
        project = self.home / "house.ifcx"
        copy = self.home / "copy.ifcx"
        wall = 'wall.create={"x1":0,"x2":3,"y1":0,"y2":0}'
        done = self.invoke("run", "--cmd", wall, "--cmd", "document.inspect", "--out", project)
        answers = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual(answers[1]["walls"], 1)
        before = project.read_bytes()
        self.invoke("run", "--in", project, "--out", copy)
        self.assertEqual(copy.read_bytes(), before)
        self.invoke("run", "--cmd", "document.inspect", "--out", project, status=1)
        self.assertEqual(project.read_bytes(), before)

    def test_explicit_roots_never_override_a_policy(self):
        policy = mcp.agent_settings_root(environment=self.env) / "bim" / "agents.json"
        policy.parent.mkdir(parents=True)
        permitted = self.home / "allowed"
        permitted.mkdir()
        policy.write_text(json.dumps({"allow":True, "writeFolder": str(permitted)}), encoding="utf-8")
        denied = self.home / "other.ifcx"
        self.invoke("run", "--cmd", "app.folders", "--out", denied, status=1)
        self.invoke("run", "--cmd", "app.folders", "--write-root", self.home, status=1)
        self.assertFalse(denied.exists())
        policy.write_text('{"allow":false}', encoding="utf-8")
        self.invoke("run", "--cmd", "app.folders", "--write-root", permitted, status=1)

    def test_requested_folders_are_scoped_to_the_session(self):
        done = self.invoke("run", "--cmd", "app.folders", "--read-root", self.home)
        self.assertEqual(json.loads(done.stdout), {"readFolder":str(self.home),"writeFolder":""})
        done = self.invoke("run", "--cmd", "app.folders")
        self.assertEqual(json.loads(done.stdout), {"readFolder":"","writeFolder":""})

    @unittest.skipUnless(os.environ.get("OPEN_BIM_STUDIO_BINARY"), "requires the native model driver")
    def test_non_ascii_target_is_the_only_file_written(self):
        area = self.home / "map é"
        area.mkdir()
        output = area / "één β.ifcx"
        self.invoke("run", "--cmd", "document.inspect", "--out", output)
        before = output.read_bytes()
        self.assertIn("openaecSchema", json.loads(before)["header"])
        self.invoke("run", "--cmd", "document.inspect", "--out", output, status=1)
        self.assertEqual(output.read_bytes(), before)
        copy = area / "twee.ifcx"
        self.invoke("run", "--in", output, "--out", copy)
        self.assertEqual(copy.read_bytes(), before)
        self.assertEqual(set(area.iterdir()), {output, copy})

    def test_unknown_assistant_gets_instructions_without_any_writes(self):
        response = self.invoke("connect", status=2)
        self.assertIn("claude", response.stderr)
        self.assertIn("mcpServers", response.stderr)
        self.assertFalse(list(self.home.iterdir()))

    def test_cursor_registration_is_repeatable_and_the_command_serves_bim_tools(self):
        settings = self.home / ".cursor" / "mcp.json"
        settings.parent.mkdir()
        other = {"command":"kept","args":["one"]}
        settings.write_text(json.dumps({"mcpServers":{"other":other},"theme":"blue"}), encoding="utf-8")
        for _ in range(2):
            self.assertIn("bim_command_search", self.invoke("connect", "cursor").stdout)
        data = json.loads(settings.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], "blue")
        self.assertEqual(data["mcpServers"]["other"], other)
        self.assertEqual(set(data["mcpServers"]), {"other", "openaec-bim"})
        entry = data["mcpServers"]["openaec-bim"]
        request = {"jsonrpc":"2.0","id":9,"method":"tools/list"}
        response = subprocess.run([entry["command"], *entry["args"]], input=json.dumps(request)+"\n",
                                  env=self.env, cwd=self.home, encoding="utf-8", capture_output=True,
                                  check=True, timeout=10)
        self.assertEqual({tool["name"] for tool in json.loads(response.stdout)["result"]["tools"]},
                         {"bim_command_run", "bim_command_search"})

    def test_auto_detect_dry_run_and_disabled_ai_never_write_config(self):
        self.env["CURSOR_AGENT"] = "1"
        path = self.home / ".cursor" / "mcp.json"
        self.assertIn("openaec-bim", self.invoke("connect", "--dry-run").stdout)
        self.assertFalse(path.exists())
        policy = mcp.agent_settings_root(environment=self.env) / "bim" / "agents.json"
        policy.parent.mkdir(parents=True)
        policy.write_text('{"allow":false}', encoding="utf-8")
        self.assertIn("disabled", self.invoke("connect", status=1).stderr)
        self.assertFalse(path.exists())

    def test_malformed_assistant_settings_survive_a_refused_connection(self):
        path = self.home / ".cursor" / "mcp.json"
        path.parent.mkdir()
        for raw in ('{bad', '{"mcpServers":[]}', '{"a":1,"a":2}', '{"mcpServers":null}'):
            path.write_text(raw, encoding="utf-8")
            self.invoke("connect", "cursor", status=1)
            self.assertEqual(path.read_text(encoding="utf-8"), raw)

    def test_explicit_folder_cannot_silently_grant_the_working_directory(self):
        self.invoke("run", "--cmd", "app.folders", "--write-root", "", status=1)
        self.invoke("run", "--cmd", "app.folders", "--read-root", "  ", status=1)

    def test_launcher_has_priority_on_registration_and_can_veto(self):
        folder = mcp.agent_settings_root(environment=self.env) / "launcher"
        folder.mkdir(parents=True)
        launcher = folder / ("launcher.exe" if os.name == "nt" else "launcher")
        launcher.touch()
        settings = {"version":1,"launcher":str(launcher),"apps":{"bim":{"allow":True}}}
        config = folder / "agents.json"
        config.write_text(json.dumps(settings), encoding="utf-8")
        plan = self.invoke("connect", "cursor", "--dry-run")
        self.assertEqual(json.loads(plan.stdout)["command"], [str(launcher),"--cli","connect","cursor"])
        settings["apps"]["bim"]["allow"] = False
        config.write_text(json.dumps(settings), encoding="utf-8")
        self.assertIn("disabled", self.invoke("connect", "cursor", status=1).stderr)
        self.assertFalse((self.home / ".cursor").exists())

    def test_dry_runs_detect_the_assistant_and_do_not_launch_it(self):
        for marker, program in (("CLAUDECODE","claude"), ("CODEX_THREAD_ID","codex"), ("GEMINI_CLI","gemini")):
            with self.subTest(client=program):
                self.env[marker] = "1"
                args = json.loads(self.invoke("connect", "--dry-run").stdout)["command"]
                self.assertEqual(args[:3],[program,"mcp","add"])
                self.assertIn("openaec-bim", args)
                self.assertEqual(args[-1], "mcp")
                del self.env[marker]
        self.assertFalse(list(self.home.iterdir()))
