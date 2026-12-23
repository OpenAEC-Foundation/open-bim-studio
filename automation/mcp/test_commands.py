# SPDX-License-Identifier: MPL-2.0
"""Shared command entry points, without a desktop or a customer document."""
import json
import unittest
from unittest.mock import patch

import open_bim_studio_mcp as mcp


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.editor = mcp.Modeller()
        self.requests = []

        def request(verb, *args):
            self.requests.append((verb, *args))
            if verb == "undo":
                raise mcp.ToolError("no undo step")
            return {"ok": True, "verb": verb}

        self.editor.request = request

    def call(self, name, **args):
        reply = mcp.handle({"id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": args}}, self.editor)
        self.assertIn("result", reply)
        return reply["result"]

    def test_discovery_and_search(self):
        payload = self.call("bim_command_list", search="DOCUMENT.INSPECT")
        commands = json.loads(payload["content"][0]["text"])["commands"]
        self.assertEqual([cmd["id"] for cmd in commands], ["document.inspect"])
        for cmd in commands:
            self.assertEqual(set(cmd), {"id", "description", "params", "needs_app", "changes"})
            self.assertFalse(cmd["params"]["additionalProperties"])
        self.assertEqual(self.requests, [])

    def test_preflight_validates_the_entire_batch(self):
        for bad in [{"command": "not.registered"}, {"command": "wall.create", "params": {}},
                    {"command": "document.inspect", "params": {"typo": 1}},
                    {"command": "selection.set", "params": {"id": 1, "also": [False]}},
                    {"command": "view.open", "params": {"name": "a\nb"}},
                    {"command": "document.inspect", "extra": True}, None]:
            reply = self.call("bim_command_run", commands=[{"command": "document.redo"}, bad])
            self.assertTrue(reply["isError"], bad)
            self.assertEqual(self.requests, [])

    def test_stop_on_first_failure_and_keep_the_successes(self):
        with patch.object(mcp.MODELLER, "request", side_effect=AssertionError):
            reply = self.call("bim_command_run", commands=[
                {"command": "wall.create", "params": {"x1": 0, "x2": 1, "y1": 2, "y2": 2}},
                {"command": "document.undo"}, {"command": "document.redo"}])
        self.assertTrue(reply["isError"])
        result = json.loads(reply["content"][0]["text"])
        self.assertEqual(result["results"], [{"ok": True, "verb": "wall"}])
        self.assertIn("no undo step", result["error"])
        self.assertEqual(self.requests, [("wall", 0, 2, 1, 2), ("undo",)])

    def test_same_document_for_both_entry_points(self):
        old = self.call("state")
        new = self.call("bim_command_run", commands=[{"command": "document.inspect"}])
        self.assertEqual(json.loads(old["content"][0]["text"]),
                         json.loads(new["content"][0]["text"])["results"][0])

    def test_authenticated_loopback_api(self):
        import http.client
        import threading
        import open_bim_studio_http as api

        server = api.create_server(self.editor, port=0, command_key="test-key")
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.shutdown)

        def fetch(path, body=None, key="test-key"):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = "Bearer " + key
                connection.request("GET" if body is None else "POST", path,
                                   None if body is None else json.dumps(body), headers)
                result = connection.getresponse()
                return result.status, json.loads(result.read())
            finally:
                connection.close()

        self.assertEqual(fetch("/v1/commands", key=None)[0], 401)
        self.assertEqual(fetch("/v1/run", {}, "wrong")[0], 401)
        self.assertEqual(fetch("/tools/launch", {})[0], 404)
        self.assertEqual(fetch("/api", {"verb": "state"})[0], 404)
        self.assertEqual(fetch("/v1/commands?search=wall.create"), (200, mcp.command_catalog("wall.create")))
        self.assertEqual(fetch("/v1/run", {"commands": [{"command": "document.redo"},
                                                        {"command": "document.undo", "params": {"x": 1}}]})[0], 400)
        self.assertEqual(self.requests, [])
        status, result = fetch("/v1/run", {"commands": [{"command": "document.inspect"},
                                                        {"command": "document.undo"}, {"command": "document.redo"}]})
        self.assertEqual(status, 422)
        self.assertEqual(result["results"], [{"ok": True, "verb": "state"}])
        self.assertEqual(self.requests, [("state",), ("undo",)])
        self.assertEqual(fetch("/v1/run", {"commands": [{"command": "document.inspect"}]})[0], 200)

    def test_cli_list_and_invalid_batch(self):
        import subprocess
        import sys
        from pathlib import Path
        cli = Path(__file__).with_name("bim-cli")
        listing = subprocess.run([sys.executable, "-B", cli, "commands", "--search", "wall.create"],
                                 capture_output=True, check=True, text=True)
        self.assertEqual(json.loads(listing.stdout), mcp.command_catalog("wall.create"))
        refused = subprocess.run([sys.executable, "-B", cli, "run"], input='{"commands":[]}',
                                 capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("error", json.loads(refused.stdout))

    def test_command_only_mcp(self):
        listed = mcp.command_message({"id": 1, "method": "tools/list"})["result"]["tools"]
        self.assertEqual({tool["name"] for tool in listed}, {"bim_command_list", "bim_command_run"})
        refused = mcp.command_message({"id": 2, "method": "tools/call", "params": {"name": "launch"}})
        self.assertEqual(refused["error"]["code"], -32602)
        self.assertNotIn("launch", [cmd["id"] for cmd in mcp.command_catalog()["commands"]])

    def test_serve_handshake(self):
        import contextlib
        import io
        import os
        from pathlib import Path
        import runpy
        import sys
        import open_bim_studio_http as api
        cli = Path(__file__).with_name("bim-cli")
        main = runpy.run_path(str(cli))["main"]

        def announce(env):
            output = io.StringIO()
            args = [str(cli), "serve", "--app", "--api-folder", str(cli.parent)]
            with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", args), \
                    patch.object(mcp.Modeller, "connect"), patch.object(api, "create_server") as create, \
                    contextlib.redirect_stdout(output):
                create.return_value.__enter__.return_value.server_port = 1234
                self.assertEqual(main(), 0)
                data = json.loads(output.getvalue())
                self.assertEqual(data["url"], "http://127.0.0.1:1234/v1")
                return data, create.call_args.kwargs["command_key"]

        data, key = announce({"OPENAEC_API_KEY": "test-key"})
        self.assertEqual(key, "test-key")
        self.assertNotIn("key", data)
        data, key = announce({})
        self.assertEqual(data["key"], key)
        self.assertNotEqual(key, announce({})[1])
