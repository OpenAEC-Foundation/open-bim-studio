#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Optional loopback-only JSON interface to the native editor and MCP tools."""
from __future__ import annotations

import argparse
import hashlib
import hmac
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path

import open_bim_studio_mcp as mcp


VERBS = {"ping", "state", "elements", "buttons", "button", "ribbon", "key", "pointer", "click", "press", "release", "drag",
         "select", "properties", "property", "wall", "slab", "system", "systemtypes", "undo", "redo", "fit", "tab",
         "grid", "gridrepeat", "cursor", "types", "typeadd", "typeduplicate", "typeset", "typeapply", "typedelete", "options", "run", "zoom", "orbit", "linear", "profile", "lineartype",
         "tag", "tags", "message", "begin", "commit", "rollback"}
MAX_BODY = 1024 * 1024


def reject_constant(value):
    raise ValueError(f"non-finite JSON number: {value}")


def command_tools():
    return [{"name": cmd["id"], "description": cmd["description"], "inputSchema": cmd["params"]}
            for cmd in mcp.command_catalog()["commands"]]


def service_description():
    paths = {}
    for route in ("/v1/health", "/v1/openapi.json", "/v1/tools"):
        operation = {"responses": {"200": {"description": "OK"}}}
        if route != "/v1/tools":
            operation["security"] = []
        paths[route] = {"get": operation}
    for tool in command_tools():
        paths["/v1/tools/" + tool["name"]] = {"post": {
            "operationId": tool["name"], "description": tool["description"],
            "requestBody": {"required": True, "content": {"application/json": {"schema": tool["inputSchema"]}}},
            "responses": {"200": {"description": "Command result"}, "401": {"description": "Unauthorized"},
                          "422": {"description": "Invalid arguments or command refused"}},
        }}
    paths["/mcp"] = {"post": {
        "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object"}}}},
        "responses": {"200": {"description": "JSON-RPC response"}, "202": {"description": "Notification accepted"}},
    }}
    return {"openapi": "3.1.0", "info": {"title": "Open BIM Studio", "version": mcp.SERVER_INFO["version"]},
            "security": [{"bearer": []}], "components": {"securitySchemes": {
                "bearer": {"type": "http", "scheme": "bearer"}}}, "paths": paths}


def create_server(modeller=None, port=8765, dispatch=None, *, command_key=None, command_key_sha256=None):
    """Construct without starting a thread; all transport operations are serialized."""
    if command_key is not None and (not command_key or not command_key.isascii()
                                    or not command_key.isprintable() or command_key.strip() != command_key):
        raise ValueError("the command key must be nonempty printable ASCII without outer whitespace")
    if command_key_sha256 is not None:
        if command_key is not None:
            raise ValueError("configure either a command key or its SHA-256 digest")
        if len(command_key_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in command_key_sha256):
            raise ValueError("API_KEY_SHA256 must contain exactly 64 hexadecimal digits")
        digest = bytes.fromhex(command_key_sha256)
        if digest == hashlib.sha256(b"").digest():
            raise ValueError("an empty key is not allowed")
    elif command_key is not None:
        digest = hashlib.sha256(command_key.encode("ascii")).digest()
    else:
        digest = None  # The separate legacy adapter has no command routes.
    modeller = modeller or mcp.MODELLER
    dispatch = dispatch or (lambda message: mcp.handle(message, modeller))

    class Handler(BaseHTTPRequestHandler):
        # Close each request to keep framing strict and avoid request smuggling.
        protocol_version = "HTTP/1.0"
        timeout = 10

        def log_message(self, *_):
            pass

        def answer(self, status, payload):
            if digest is not None and status >= 400:
                code, hint = {
                    401: ("unauthorized", "Supply the session bearer key."),
                    403: ("forbidden", "Use a local client on the loopback address."),
                    404: ("not_found", "Check the path and the command names at /v1/tools."),
                    405: ("method_not_allowed", "Use POST for MCP requests."),
                    422: ("command_failed", "Check the command parameters and editor state."),
                    503: ("busy", "Retry after the current request completes."),
                }.get(status, ("invalid_request", "Check the request format in /v1/openapi.json."))
                payload = {**payload, "error_code": code, "melding": payload["error"], "remedie": hint}
            content = b"" if status == 202 else json.dumps(payload, allow_nan=False).encode("utf-8")
            self.send_response(status)
            if status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            if status == 405:
                self.send_header("Allow", "POST")
            if content:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

        def check_client(self):
            allowed_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if len(self.headers.get_all("Host", [])) != 1 or self.headers.get("Host", "").lower() not in allowed_hosts:
                self.answer(403, {"ok": False, "error": "Host must name this loopback endpoint"})
                return False
            # There is no browser frontend on this endpoint. Refuse all browser-origin requests,
            # including Origin:null, rather than granting CORS or trusting DNS aliases.
            if "Origin" in self.headers or self.headers.get("Sec-Fetch-Site", "none") != "none":
                self.answer(403, {"ok": False, "error": "browser-origin requests are not allowed"})
                return False
            public = self.command == "GET" and self.path in ("/v1/health", "/v1/openapi.json")
            if digest is not None and not public:
                values = self.headers.get_all("Authorization", [])
                if len(values) != 1 or not values[0].startswith("Bearer ") or not hmac.compare_digest(
                        hashlib.sha256(values[0][7:].encode("latin-1")).digest(), digest):
                    self.answer(401, {"error": "authorization required"})
                    return False
            return True

        def do_GET(self):
            if not self.check_client():
                return
            if digest is not None:
                if self.path == "/v1/health":
                    self.answer(200, {"status": "ok", "name": "Open BIM Studio", "version": mcp.SERVER_INFO["version"]})
                    return
                if self.path == "/v1/openapi.json":
                    self.answer(200, service_description())
                    return
                if self.path == "/v1/tools":
                    self.answer(200, {"tools": command_tools()})
                    return
                if self.path == "/mcp":
                    self.answer(405, {"error": "server-initiated streams are not available"})
                    return
                if self.path.partition("?")[0] not in ("/v1/commands", "/commands"):
                    self.answer(404, {"error": "unknown endpoint"})
                    return
                query = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
                if set(query) - {"search"} or len(query.get("search", [])) > 1:
                    self.answer(400, {"error": "only one optional search parameter is accepted"})
                    return
                self.answer(200, mcp.command_catalog(query.get("search", [""])[0]))
                return
            if self.path != "/health":
                self.answer(404, {"ok": False, "error": "unknown endpoint"})
                return
            self.answer(200, {"ok": True, "server": mcp.SERVER_INFO,
                              "api_folder": str(modeller.folder) if modeller.folder else None,
                              "api_configured": modeller.folder is not None,
                              "transport": "loopback-http-to-native-folder"})

        def serve_mcp(self, payload):
            version = self.headers.get("MCP-Protocol-Version", mcp.PROTOCOL_VERSION)
            if version != mcp.PROTOCOL_VERSION:
                self.answer(400, {"error": "unsupported MCP protocol version"})
                return
            if payload.get("jsonrpc") != "2.0" or not isinstance(payload.get("method"), str):
                self.answer(400, {"error": "expected a JSON-RPC request or notification"})
                return
            response = mcp.command_message(payload, modeller)
            if response and payload["method"] == "initialize" and "result" in response:
                response["result"]["protocolVersion"] = mcp.PROTOCOL_VERSION
            self.answer(202 if response is None else 200, response)

        def do_POST(self):
            lengths = self.headers.get_all("Content-Length", [])
            if "Transfer-Encoding" in self.headers or len(lengths) != 1:
                self.answer(400, {"ok": False, "error": "one Content-Length is required; chunked encoding is not supported"})
                return
            try:
                length = int(lengths[0])
                if not 0 < length <= MAX_BODY:
                    raise ValueError("JSON body must be between 1 byte and 1 MiB")
                self.connection.settimeout(10)
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("incomplete JSON body")
            except (ValueError, OSError) as error:
                self.answer(400, {"ok": False, "error": str(error)})
                return
            # Consume a well-framed body before rejecting its headers. HTTP clients
            # may write headers/body separately; closing with unread incoming bytes
            # can reset the TCP connection and discard the intended JSON error.
            if not self.check_client():
                return
            if self.headers.get_content_type() != "application/json":
                self.answer(415, {"ok": False, "error": "Content-Type must be application/json"})
                return
            single = digest is not None and self.path.startswith("/v1/tools/")
            try:
                payload = json.loads(raw.decode("utf-8"), parse_constant=reject_constant)
                if not isinstance(payload, dict):
                    raise ValueError("JSON body must be an object")
            except (ValueError, UnicodeError, OSError, RecursionError) as error:
                self.answer(422 if single else 400, {"ok": False, "error": str(error)})
                return
            # One request may run in the editor and one may wait. Do not
            # let a queue of pending edits accumulate behind a slow operation.
            slots = self.server.command_slots
            if slots is not None and not slots.acquire(blocking=False):
                self.answer(503, {"error": "two commands are already pending"})
                return
            try:
                with self.server.operation_lock:
                    if digest is not None:
                        if self.path == "/mcp":
                            self.serve_mcp(payload)
                            return
                        if single:
                            name = self.path[len("/v1/tools/"):]
                            name = mcp.COMMAND_ALIASES.get(name, name)
                            if name not in mcp.COMMANDS:
                                self.answer(404, {"error": "unknown command"})
                                return
                            result = mcp.run_commands(modeller, [{"command": name, "params": payload}])
                            if "error" in result:
                                self.answer(422, {"error": result["error"]})
                            else:
                                self.answer(200, result["results"][0])
                            return
                        if self.path not in ("/v1/run", "/run"):
                            self.answer(404, {"error": "unknown endpoint"})
                            return
                        if set(payload) != {"commands"}:
                            raise ValueError("expected only a commands array")
                        result = mcp.run_commands(modeller, payload["commands"])
                        self.answer(422 if "error" in result else 200, result)
                    elif self.path == "/api":
                        if set(payload) - {"verb", "arguments"}:
                            raise ValueError("use verb and optional arguments fields")
                        verb, arguments = payload.get("verb"), payload.get("arguments", [])
                        if not isinstance(verb, str) or verb not in VERBS:
                            raise ValueError("unknown native API verb")
                        if not isinstance(arguments, list) or any(type(arg) not in (str, int, float) for arg in arguments):
                            raise ValueError("arguments must be an array of strings or numbers")
                        if any(isinstance(arg, float) and not math.isfinite(arg) for arg in arguments):
                            raise ValueError("arguments must be finite")
                        try:
                            mcp.check_agent_choice(modeller)
                        except mcp.ToolError as denied:
                            self.answer(403, {"ok": False, "error": str(denied)})
                            return
                        result = modeller.request(verb, *arguments)
                        self.answer(200, result)
                    elif self.path.startswith("/tools/") and self.path.count("/") == 2:
                        name = self.path[len("/tools/"):]
                        if name not in mcp.TOOLS or name in {"bim_command_list", "bim_command_search", "bim_command_run"}:
                            self.answer(404, {"ok": False, "error": "unknown tool"})
                            return
                        result = dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                           "params": {"name": name, "arguments": payload}})
                        if "error" in result:
                            self.answer(400, {"ok": False, "error": result["error"]["message"]})
                        else:
                            self.answer(422 if result["result"].get("isError") else 200, result["result"])
                    else:
                        self.answer(404, {"ok": False, "error": "unknown endpoint"})
            except (ValueError, TypeError) as error:
                self.answer(422 if single else 400, {"ok": False, "error": str(error)})
            except (mcp.ToolError, OSError) as error:
                self.answer(503, {"ok": False, "error": str(error)})
            finally:
                if slots is not None:
                    slots.release()

        def do_OPTIONS(self):
            self.answer(403, {"ok": False, "error": "CORS is not enabled"})

    listener = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    listener.daemon_threads = True
    listener.operation_lock = modeller.request_lock
    listener.command_slots = BoundedSemaphore(2) if digest is not None else None
    return listener


def main(argv=None):
    parser = argparse.ArgumentParser(description="Open BIM Studio loopback HTTP JSON API (no CORS)")
    parser.add_argument("--api-folder", default=os.environ.get("OPEN_BIM_STUDIO_API_FOLDER"), required=False)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--port", type=int, default=8765)
    config = parser.parse_args(argv)
    if config.api_folder:
        mcp.MODELLER.folder = Path(config.api_folder).expanduser().resolve()
    mcp.MODELLER.pid = config.pid
    listener = create_server(port=config.port)
    print(f"Open BIM Studio HTTP API: http://127.0.0.1:{listener.server_port}", flush=True)
    try:
        listener.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        listener.server_close()
        mcp.MODELLER.close()


if __name__ == "__main__":
    main()
