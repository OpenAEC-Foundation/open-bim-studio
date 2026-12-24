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

        def request(verb, *args, timeout=None):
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

    def test_headless_commands_are_discoverable_without_a_window(self):
        for name in ("file.new", "selection.set", "tool.options", "ribbon.buttons"):
            descriptor, = mcp.command_catalog(name)["commands"]
            self.assertFalse(descriptor["needs_app"], name)
            self.assertEqual(descriptor["id"], name)
        self.assertEqual(mcp.command_catalog("empty project")["commands"][0]["id"], "file.new")
        self.assertTrue(mcp.command_catalog("file.new")["commands"][0]["changes"])
        self.assertEqual(mcp.run_commands(self.editor, [{"command": "selection.set", "params": {"id": 8}}]),
                         {"results": [{"ok": True, "verb": "select"}]})
        self.assertEqual(self.requests, [("select", 8)])

    def test_ifc_export_is_a_read_only_command_without_paths(self):
        descriptor, = mcp.command_catalog("ifc.export")["commands"]
        self.assertFalse(descriptor["needs_app"])
        self.assertFalse(descriptor["changes"])
        self.assertEqual(set(descriptor["params"]["properties"]), {"schema"})
        command = {"command": "ifc.export"}
        self.assertIn("error", mcp.run_commands(self.editor, [command]))
        self.assertFalse(self.requests)
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        for params in ({"schema": "IFC2X3"}, {"schema": 4}, {"path": "target.ifc"}, {"config": "file"}):
            with self.assertRaisesRegex(ValueError, "Accepted parameters"):
                mcp.run_commands(private, [{"command": "document.undo"}, dict(command, params=params)])
        with patch.object(mcp, "agent_choice", return_value={"allow": False}):
            self.assertIn("error", mcp.run_commands(private, [command]))
        self.assertIsNone(private.process)
        for reply in ({"ok": True}, {"ok": True, "schema": "IFC4", "step": "ISO-10303-21;"},
                      {"ok": True, "schema": "IFC4X3_ADD2", "step": "ISO-10303-21;"}):
            with patch.object(private, "request", return_value=reply):
                self.assertIn("error", mcp.run_commands(private, [command]))

    def test_discovery_and_search(self):        self.assertIsNone(private.process)

    def test_discovery_and_search(self):
        payload = self.call("bim_command_list", search="DOCUMENT.INSPECT")
        commands = json.loads(payload["content"][0]["text"])["commands"]
        self.assertEqual([cmd["id"] for cmd in commands], ["document.inspect"])
        for cmd in commands:
            self.assertEqual(set(cmd), {"id", "description", "params", "needs_app", "changes"})
            self.assertFalse(cmd["params"]["additionalProperties"])
        self.assertEqual(self.requests, [])

    def search(self, **args):
        reply = mcp.command_message({"id": 1, "method": "tools/call",
                                     "params": {"name": "bim_command_search", "arguments": args}})
        return json.loads(reply["result"]["content"][0]["text"])

    def test_legacy_partial_id_stays_specific(self):
        for tool in ("bim_command_list", "bim_command_search"):
            reply = self.call(tool, search="DOCUMENT.INS")
            entries = json.loads(reply["content"][0]["text"])["commands"]
            self.assertEqual([cmd["id"] for cmd in entries], ["document.inspect"])

    def test_compact_search_and_no_match(self):
        for args in [{}, {"search": "  "}]:
            self.assertEqual(self.search(**args), {"names": list(mcp.COMMANDS)})
        self.assertEqual(self.search(search="zzzzzzz"),
                         {"commands": [], "groups": sorted({key.split(".")[0] for key in mcp.COMMANDS})})
        self.assertEqual(self.requests, [])

    def test_search_keywords_partial_match_and_limits(self):
        for term, first in [("storeys query xxyyzz", "schedule.query"), ("snapshot", "app.screenshot"),
                            ("gridRepeat", "grid.repeat"), ("walls create", "wall.create")]:
            result = self.search(search=term)
            self.assertEqual(result["commands"][0]["id"], first)
            self.assertTrue(all("keywords" not in entry for entry in result["commands"]))
        query = " ".join(mcp.COMMANDS)
        result = self.search(search=query)
        self.assertEqual(len(result["commands"]), 20)
        self.assertEqual(result["total"], len(mcp.COMMANDS))
        self.assertEqual(self.search(search=query, max=1)["commands"], result["commands"][:1])
        for bad in [0, -5, True, 1.5, "12"]:
            self.assertTrue(self.call("bim_command_search", max=bad)["isError"])

    def test_search_common_drawing_and_grid_terms(self):
        for phrase, target in [("drawings", "sheet.placeView"), ("axes", "grid.create"),
                               ("spacings", "grid.repeat"), ("setting", "tool.options")]:
            with self.subTest(search=phrase):
                result = self.search(search=phrase)
                self.assertEqual([row["id"] for row in result["commands"][:1]], [target])
                self.assertNotIn("keywords", result["commands"][0])
                catalog = mcp.command_catalog(phrase, launcher=True)["commands"]
                self.assertEqual(catalog[0]["id"], target)
                self.assertIn(phrase, catalog[0]["keywords"])

    def test_launcher_catalog_offline(self):
        import subprocess
        import sys
        from pathlib import Path
        cli = Path(__file__).with_name("bim-cli")
        output = subprocess.run([sys.executable, "-B", cli, "commands", "--json"],
                                capture_output=True, check=True, text=True)
        data = json.loads(output.stdout)
        self.assertEqual((data["app"], data["name"], data["version"]),
                         ("bim", "Open BIM Studio", mcp.SERVER_INFO["version"]))
        self.assertEqual([cmd["id"] for cmd in data["commands"]], list(mcp.COMMANDS))
        for cmd in data["commands"]:
            self.assertIsInstance(cmd["keywords"], list)
            self.assertTrue(all(isinstance(word, str) for word in cmd["keywords"]))
            self.assertTrue(cmd["keywords"])
        self.assertEqual(self.requests, [])

    def rpc(self, method, params):
        return mcp.handle({"jsonrpc": "2.0", "id": 7, "method": method, "params": params}, self.editor)

    def test_resource_discovery_makes_no_editor_requests(self):
        caps = self.rpc("initialize", {})["result"]["capabilities"]
        self.assertIn("resources", caps)
        resources = self.rpc("resources/list", {})["result"]["resources"]
        self.assertEqual({row["uri"]: row["mimeType"] for row in resources}, {
            "bim://document/elements": "application/json",
            "bim://document/preview": "image/svg+xml",
            "bim://selection/properties": "application/json",
            "bim://app/screenshot": "image/png",
        })
        self.assertEqual(self.requests, [])

    def test_resources_use_the_current_session_and_refresh_on_read(self):
        for uri, verb in [("bim://document/elements", "elements"),
                          ("bim://selection/properties", "properties"),
                          ("bim://document/elements", "elements")]:
            result = self.rpc("resources/read", {"uri": uri})["result"]["contents"]
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["uri"], uri)
            self.assertEqual(result[0]["mimeType"], "application/json")
            self.assertEqual(json.loads(result[0]["text"]), {"ok": True, "verb": verb})
        self.assertEqual(self.requests, [("elements",), ("properties",), ("elements",)])

    def test_resource_read_rejects_bad_uris_before_dispatch(self):
        for params in [{}, [], {"uri": []}]:
            self.assertEqual(self.rpc("resources/read", params)["error"]["code"], -32602)
        for uri in ["file:///tmp/test", "bim://document/undo", "bim://app/screenshot?whole_screen=1"]:
            self.assertEqual(self.rpc("resources/read", {"uri": uri})["error"]["code"], -32002)
        self.assertEqual(self.requests, [])

    def test_preview_requires_private_access_and_never_accepts_an_output_path(self):
        descriptor, = mcp.command_catalog("document.preview")["commands"]
        self.assertFalse(descriptor["needs_app"])
        self.assertFalse(descriptor["changes"])
        self.assertEqual(descriptor["params"]["properties"], {})
        request = {"command": "document.preview"}
        self.assertIn("error", mcp.run_commands(self.editor, [request]))
        self.assertEqual(self.requests, [])
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        for key in ("save_to", "path", "whole_screen"):
            with self.assertRaises(ValueError):
                mcp.run_commands(private, [dict(request, params={key: "x.svg"})])
        with patch.object(mcp, "agent_choice", return_value={"allow": False}):
            self.assertIn("error", mcp.run_commands(private, [request]))
            self.assertIn("error", mcp.handle({"id": 8, "method": "resources/read",
                                              "params": {"uri": "bim://document/preview"}}, private))
        self.assertIsNone(private.process)
        for data in ("", '<svg xmlns="http://www.w3.org/2000/svg"><image href="file:x"/></svg>'):
            with patch.object(private, "request", return_value={"ok": True, "svg": data}):
                self.assertIn("error", mcp.run_commands(private, [request]))

    def test_screenshot_is_read_only_and_restricted_to_the_app(self):        self.assertIsNone(private.process)

    def test_screenshot_is_read_only_and_restricted_to_the_app(self):
        descriptor, = mcp.command_catalog("app.screenshot")["commands"]
        self.assertTrue(descriptor["needs_app"])
        self.assertFalse(descriptor["changes"])
        self.assertEqual(descriptor["params"]["properties"], {})
        with patch.object(self.editor, "screenshot", return_value=b"PNG") as capture:
            for params in [{"whole_screen": True}, {"save_to": "bad.png"}]:
                reply = self.call("bim_command_run", commands=[{"command": "document.redo"},
                                                               {"command": "app.screenshot", "params": params}])
                self.assertTrue(reply["isError"])
            self.assertEqual(self.requests, [])
            capture.assert_not_called()
            result = self.call("bim_command_run", commands=[{"command": "app.screenshot"}])
            self.assertEqual(json.loads(result["content"][0]["text"])["results"],
                             [{"mimeType": "image/png", "data": "UE5H"}])
            capture.assert_called_once_with(False)
            capture.reset_mock()
            uri = "bim://app/screenshot"
            result = self.rpc("resources/read", {"uri": uri})["result"]
            self.assertEqual(result, {"contents": [{"uri": uri, "mimeType": "image/png", "blob": "UE5H"}]})
            capture.assert_called_once_with(False)

    def test_disconnected_session_never_captures_a_window(self):
        with patch.object(self.editor, "request", side_effect=mcp.ToolError("not connected")), \
                patch.object(self.editor, "screenshot") as capture:
            reply = self.rpc("resources/read", {"uri": "bim://app/screenshot"})
            self.assertIn("not connected", reply["error"]["message"])
            reply = mcp.run_commands(self.editor, [{"command": "app.screenshot"}, {"command": "document.redo"}])
            self.assertEqual(reply["results"], [])
            self.assertIn("not connected", reply["error"])
            capture.assert_not_called()

    def test_save_rejects_source_and_export_paths_before_contacting_the_editor(self):
        for path in ("folder/legacy.BIM", "model.ifc", "office.rvt", "untitled", "x.ifcx.bim",
                     "one.ifcx\ntwo.ifcx", "one.ifcx\x00two.ifcx"):
            with self.subTest(path=path):
                result = self.call("save", path=path)
                self.assertTrue(result.get("isError"), result)
                self.assertIn(".ifcx", result["content"][0]["text"])
        self.assertEqual(self.requests, [])
        self.call("save", path="models/house.IFCX")
        self.call("save", path="models/house.IfCxB")
        self.call("save")
        self.assertEqual(self.requests, [("save", "models/house.IFCX"),
                                         ("save", "models/house.IfCxB"), ("save",)])

    def test_schedule_schema_uses_only_the_live_column_headers(self):
        descriptor, = mcp.command_catalog("schedule.schema")["commands"]
        self.assertFalse(descriptor["needs_app"])
        self.assertFalse(descriptor["changes"])
        self.assertEqual(self.search(search="SQL query")["commands"][0]["id"], "schedule.query")
        self.assertEqual(self.search(search="SQL column hints")["commands"][0]["id"], "schedule.schema")
        names = descriptor["params"]["properties"]["table"]["enum"]
        self.assertCountEqual(names, ["walls", "slabs", "columns", "beams", "openings", "spaces",
                                     "types", "levels", "groups", "group_members", "properties"])
        header = {"ok": True, "rows": 0, "csv": "id,future_field\n"}
        with patch.object(self.editor, "request", return_value=header) as request:
            reply = self.call("bim_command_run", commands=[{"command": "schedule.schema", "params": {"table": "walls"}}])
            self.assertEqual(json.loads(reply["content"][0]["text"])["results"],
                             [{"ok": True, "tables": {"walls": ["id", "future_field"]}}])
            request.assert_called_once_with("schedule", "SELECT * FROM walls LIMIT 0")
            request.reset_mock()
            result = mcp.run_commands(self.editor, [{"command": "schedule.schema"}])
            self.assertEqual(result["results"][0]["tables"], {name: ["id", "future_field"] for name in names})
            self.assertEqual([call.args for call in request.call_args_list],
                             [("schedule", f"SELECT * FROM {name} LIMIT 0") for name in names])

    def test_schedule_schema_via_authenticated_http(self):
        fetch = self.start_api(command_key="test-key")
        endpoint = "/v1/tools/schedule.schema"
        self.assertEqual(fetch(endpoint, {}, key=None)[0], 401)
        self.assertEqual(fetch(endpoint, {"table": "unknown"})[0], 422)
        self.assertFalse(self.requests)
        header = {"ok": True, "rows": 0, "csv": "id,elevation\r\n"}
        with patch.object(self.editor, "request", return_value=header) as request:
            self.assertEqual(fetch(endpoint, {"table": "levels"}),
                             (200, {"ok": True, "tables": {"levels": ["id", "elevation"]}}))
            request.assert_called_once_with("schedule", "SELECT * FROM levels LIMIT 0")

    def test_schedule_schema_rejects_bad_input_before_any_edits(self):
        for params in [{"table": ""}, {"table": "unknown"}, {"table": "walls; DELETE"}, {"table": ["walls"]},
                       {"table": None}, {"sql": "SELECT * FROM walls"}, {"path": "out.csv"}]:
            with self.subTest(params=params), self.assertRaisesRegex(ValueError, "schedule.schema"):
                mcp.run_commands(self.editor, [{"command": "document.redo"},
                                               {"command": "schedule.schema", "params": params}])
        self.assertFalse(self.requests)

    def test_schedule_schema_refuses_invalid_headers_and_stops_if_access_changes(self):
        command = {"command": "schedule.schema"}
        for row_count, csv in [(1, "id\n"), (False, "id\n"), (0, None), (0, ""), (0, "id,id\n"),
                               (0, "id,\n"), (0, "id,not a column\n"), (0, "id\nprivate-value\n")]:
            reply = {"ok": True, "rows": row_count, "csv": csv}
            with patch.object(self.editor, "request", return_value=reply) as request:
                result = mcp.run_commands(self.editor, [command])
                self.assertEqual(result["results"], [])
                self.assertIn("error", result)
                self.assertNotIn("private-value", result["error"])
                self.assertEqual(request.call_count, 1)
        with patch.object(mcp, "agent_choice", side_effect=[None, {"allow": False}]), \
                patch.object(self.editor, "request", return_value={"ok": True, "rows": 0, "csv": "id\n"}) as request:
            result = mcp.run_commands(self.editor, [command])
            self.assertIn("disabled", result["error"])
            self.assertFalse(result["results"])
            self.assertEqual(request.call_count, 1)

    def test_schedule_query_is_a_read_only_command(self):
        descriptor, = mcp.command_catalog("schedule.query")["commands"]
        self.assertFalse(descriptor["needs_app"])
        self.assertFalse(descriptor["changes"])
        self.assertEqual(descriptor["params"]["required"], ["sql"])
        self.assertIn("schedule.schema", descriptor["description"])
        for quantity in ("net_area", "volume", "ifc_class", "element_id", "JOIN"):
            self.assertIn(quantity, descriptor["description"])
        sql = "SELECT name, member_count FROM groups"
        reply = self.call("bim_command_run", commands=[{"command": "schedule.query", "params": {"sql": sql}}])
        self.assertEqual(json.loads(reply["content"][0]["text"])["results"][0]["verb"], "schedule")
        self.assertEqual(self.requests, [("schedule", sql)])

    def test_schedule_input_is_one_statement_argument(self):
        for params in [{}, {"sql": "SELECT " + "x" * 1024}, {"sql": 3}, {"sql": "SELECT * FROM walls\nundo"},
                       {"sql": "SELECT * FROM levels", "path": "out.csv"}]:
            reply = self.call("bim_command_run", commands=[{"command": "document.redo"},
                                                          {"command": "schedule.query", "params": params}])
            self.assertTrue(reply["isError"])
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

    def start_api(self, **config):
        import http.client
        import threading
        import open_bim_studio_http as api

        server = api.create_server(self.editor, port=0, **config)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.shutdown)

        def fetch(path, body=None, key="test-key", **extra_headers):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                headers = {"Content-Type": "application/json", **extra_headers}
                if key:
                    headers["Authorization"] = "Bearer " + key
                connection.request("GET" if body is None else "POST", path,
                                   None if body is None else json.dumps(body), headers)
                result = connection.getresponse()
                return result.status, json.loads(result.read() or "null")
            finally:
                connection.close()

        fetch.server = server
        return fetch

    def test_disabled_choice_blocks_both_http_interfaces(self):
        fetch = self.start_api(command_key="test-key")
        legacy = self.start_api()
        with patch.object(mcp, "agent_choice", return_value={"allow": False}):
            self.assertEqual(fetch("/v1/tools/document.inspect", {})[0], 422)
            self.assertEqual(legacy("/api", {"verb": "state"}, key=None)[0], 403)
            self.assertEqual(legacy("/tools/state", {}, key=None)[0], 422)
            self.assertEqual(fetch("/v1/health", key=None)[0], 200)
        self.assertEqual(self.requests, [])
        self.assertEqual(fetch("/v1/tools/document.inspect", {})[0], 200)
        self.assertEqual(self.requests, [("state",)])

    def test_folder_command_via_http_mcp_and_private_session(self):
        fetch = self.start_api(command_key="test-key")
        expected = {"readFolder": "", "writeFolder": ""}
        batch = [{"command": "app.folders"}]
        private = mcp.ModelSession()
        self.addCleanup(private.close)
        with patch.object(mcp, "agent_choice", return_value={"allow": True}):
            self.assertEqual(fetch("/v1/tools/app.folders", {}), (200, expected))
            result = self.call("bim_command_run", commands=batch)
            self.assertEqual(json.loads(result["content"][0]["text"])["results"], [expected])
            self.assertEqual(mcp.run_commands(private, batch)["results"], [expected])
        self.assertIsNone(private.process)
        self.assertEqual(self.requests, [])

    def test_public_service_metadata_and_protected_catalogue(self):
        fetch = self.start_api(command_key="test-key")
        status, health = fetch("/v1/health", key=None)
        self.assertEqual(status, 200)
        self.assertEqual(health, {"status": "ok", "name": "Open BIM Studio", "version": mcp.SERVER_INFO["version"]})
        status, spec = fetch("/v1/openapi.json", key=None)
        self.assertEqual(status, 200)
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertNotIn("test-key", json.dumps(spec))
        self.assertEqual(spec["paths"]["/v1/health"]["get"]["security"], [])
        self.assertEqual(fetch("/v1/health", key=None, Origin="null")[0], 403)
        self.assertEqual(fetch("/v1/health", key=None, Host="example.org")[0], 403)
        status, result = fetch("/v1/tools")
        self.assertEqual(status, 200)
        self.assertEqual([tool["name"] for tool in result["tools"]], list(mcp.COMMANDS))
        for tool in result["tools"]:
            post = spec["paths"]["/v1/tools/" + tool["name"]]["post"]
            self.assertEqual(post["requestBody"]["content"]["application/json"]["schema"], tool["inputSchema"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertEqual(self.requests, [])

    def test_single_command_contract_and_errors(self):
        fetch = self.start_api(command_key="test-key")
        for path, body, key, expected in [
            ("/v1/tools", None, None, 401), ("/v1/tools/document.inspect", {}, "bad", 401),
            ("/v1/tools/launch", {}, "test-key", 404), ("/v1/tools/wall.create", {}, "test-key", 422),
            ("/v1/tools/document.inspect", {"extra": 1}, "test-key", 422),
            ("/v1/tools/document.inspect", [], "test-key", 422), ("/mcp", {}, None, 401),
        ]:
            status, error = fetch(path, body, key)
            self.assertEqual(status, expected, path)
            self.assertTrue(all(error[field] for field in ("error_code", "melding", "remedie")))
        self.assertEqual(self.requests, [])
        self.assertEqual(fetch("/v1/tools/document.inspect", {}), (200, {"ok": True, "verb": "state"}))
        status, error = fetch("/v1/tools/document.undo", {})
        self.assertEqual(status, 422)
        self.assertIn("no undo step", error["melding"])
        self.assertEqual(self.requests, [("state",), ("undo",)])

    def test_http_still_places_views_by_the_previous_command_id(self):
        fetch = self.start_api(command_key="test-key")
        params = {"sheet":"A-101","view":"Ground floor","x":100,"y":110}
        for name in ("sheet.place_view","sheet.placeView"):
            self.assertEqual(fetch("/v1/tools/" + name, params)[0], 200)
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(self.requests[0], self.requests[1])
        self.assertEqual(self.requests[0][0], "placeview")

    def test_http_mcp_shares_the_same_editor_and_restricted_tools(self):
        fetch = self.start_api(command_key="test-key")
        self.assertEqual(fetch("/mcp")[0], 405)
        init = {"jsonrpc": "2.0", "id": 8, "method": "initialize", "params": {}}
        status, answer = fetch("/mcp", init)
        self.assertEqual(status, 200)
        self.assertEqual(answer["result"]["protocolVersion"], mcp.PROTOCOL_VERSION)
        self.assertEqual(fetch("/mcp", init, **{"MCP-Protocol-Version": "unknown"})[0], 400)
        notice = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        self.assertEqual(fetch("/mcp", notice), (202, None))
        query = {"jsonrpc": "2.0", "id": 9, "method": "tools/list"}
        status, listing = fetch("/mcp", query)
        self.assertEqual({row["name"] for row in listing["result"]["tools"]},
                         {"bim_command_search", "bim_command_run"})
        query.update(method="tools/call", params={"name": "launch"})
        self.assertEqual(fetch("/mcp", query)[1]["error"]["code"], -32602)
        query["params"] = {"name": "bim_command_run",
                           "arguments": {"commands": [{"command": "document.inspect"}, {"command": "document.undo"}]}}
        result = fetch("/mcp", query)[1]["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(self.requests, [("state",), ("undo",)])

    def test_command_server_bounds_pending_requests(self):
        fetch = self.start_api(command_key="test-key")
        # Simulate both slots busy without a timing-sensitive race on the editor lock.
        slots = fetch.server.command_slots
        self.assertTrue(slots.acquire(blocking=False))
        self.assertTrue(slots.acquire(blocking=False))
        try:
            status, error = fetch("/v1/tools/document.inspect", {})
            self.assertEqual((status, error["error_code"]), (503, "busy"))
            self.assertEqual(self.requests, [])
            self.assertEqual(fetch("/v1/health", key=None)[0], 200)
        finally:
            slots.release()
            slots.release()
        for _ in range(3):
            self.assertEqual(fetch("/v1/tools/nonexistent", {})[0], 404)
        self.assertEqual(fetch("/v1/tools/document.inspect", {})[0], 200)
        self.assertEqual(self.requests, [("state",)])

    def test_old_url_joining_clients_can_still_send_batches(self):
        fetch = self.start_api(command_key="test-key")
        self.assertEqual(fetch("/commands", key=None)[0], 401)
        self.assertEqual(fetch("/commands?search=view.fit"), (200, mcp.command_catalog("view.fit")))
        batch = {"commands": [{"command": "document.inspect"}]}
        self.assertEqual(fetch("/run", batch, key=None)[0], 401)
        self.assertEqual(fetch("/run", batch), fetch("/v1/run", batch))

    def test_configured_digest(self):
        import hashlib
        digest = hashlib.sha256(b"test-key").hexdigest()
        fetch = self.start_api(command_key_sha256=digest)
        self.assertEqual(fetch("/v1/tools")[0], 200)
        for key in [digest, None, "wrong", "test-key "]:
            self.assertEqual(fetch("/v1/tools", key=key)[0], 401)
        for invalid in ["", "invalid", "g" * 64, hashlib.sha256(b"").hexdigest()]:
            with self.assertRaises(ValueError):
                self.start_api(command_key_sha256=invalid)
        with self.assertRaises(ValueError):
            self.start_api(command_key_sha256=digest, command_key="test-key")

    def test_authenticated_loopback_api(self):
        fetch = self.start_api(command_key="test-key")
        self.assertEqual(fetch("/v1/commands", key=None)[0], 401)
        self.assertEqual(fetch("/v1/run", {}, "wrong")[0], 401)
        with patch.object(self.editor, "screenshot", return_value=b"PNG") as capture:
            shot = {"commands": [{"command": "app.screenshot"}]}
            self.assertEqual(fetch("/v1/run", shot, key=None)[0], 401)
            self.assertEqual(fetch("/v1/run", {"commands": [{"command": "app.screenshot",
                                                              "params": {"whole_screen": True}}]})[0], 400)
            capture.assert_not_called()
            self.assertEqual(self.requests, [])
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
        with patch.object(self.editor, "screenshot", return_value=b"PNG") as capture:
            self.assertEqual(fetch("/v1/run", shot),
                             (200, {"results": [{"mimeType": "image/png", "data": "UE5H"}]}))
            capture.assert_called_once_with(False)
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

    def test_offline_command_reference_tracks_the_registry(self):
        import re
        import subprocess
        import sys
        from pathlib import Path
        cli = Path(__file__).with_name("bim-cli")

        def reference(*args):
            result = subprocess.run([sys.executable, "-B", cli, "commands", "--markdown", *args],
                                    capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        manual = reference()
        entries = re.findall(r"^## `([^`]+)`$", manual, re.MULTILINE)
        self.assertEqual(entries, list(mcp.COMMANDS))
        examples = re.findall(r"```json\n(.*?)\n```", manual, re.DOTALL)
        self.assertEqual(len(examples), len(entries))
        for name, example in zip(entries, examples):
            batch = json.loads(example)["commands"]
            self.assertEqual([item["command"] for item in batch], [name])
            mcp.validate_commands(batch)
        one_page = reference("--search", "app.screenshot")
        self.assertIn("## `app.screenshot`", one_page)
        self.assertNotIn("## `document.undo`", one_page)
        self.assertNotIn("save_to", one_page)

    def test_command_only_mcp(self):
        resources = mcp.command_message({"id": 1, "method": "resources/list"})["result"]["resources"]
        self.assertEqual({row["uri"] for row in resources}, set(mcp.RESOURCES))
        listed = mcp.command_message({"id": 1, "method": "tools/list"})["result"]["tools"]
        self.assertEqual({tool["name"] for tool in listed}, {"bim_command_search", "bim_command_run"})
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
                self.assertEqual(data["url"], "http://127.0.0.1:1234")
                if "API_KEY_SHA256" in env:
                    self.assertNotIn("key", data)
                    self.assertNotIn("command_key", create.call_args.kwargs)
                    return data, create.call_args.kwargs["command_key_sha256"]
                return data, create.call_args.kwargs["command_key"]

        _, digest = announce({"API_KEY_SHA256": "1" * 64})
        self.assertEqual(digest, "1" * 64)
        data, key = announce({"OPENAEC_API_KEY": "test-key"})
        self.assertEqual(key, "test-key")
        self.assertNotIn("key", data)
        data, key = announce({})
        self.assertEqual(data["key"], key)
        self.assertNotEqual(key, announce({})[1])
