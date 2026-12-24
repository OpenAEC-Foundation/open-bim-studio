# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Explicit, user-scoped registration of the two command tools."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import open_bim_studio_mcp as mcp


SERVER = "openaec-bim"
MARKERS = {
    "claude": ("CLAUDECODE",),
    "codex": ("CODEX_THREAD_ID", "CODEX_SANDBOX", "CODEX_CI"),
    "gemini": ("GEMINI_CLI",),
    "cursor": ("CURSOR_AGENT",),
    "claude-desktop": (),
}


def save_registration(path, server):
    """Preserve other settings and decline ambiguous or concurrently edited files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError(f"Expected a regular settings file at {path}.")
    before = path.read_bytes() if path.exists() else None
    settings = {} if before is None else json.loads(before.decode("utf-8-sig"), object_pairs_hook=mcp.unique_agent_fields)
    if not isinstance(settings, dict) or not isinstance(settings.setdefault("mcpServers", {}), dict):
        raise ValueError(f"Invalid MCP settings in {path}.")
    if settings["mcpServers"].get(SERVER) == server:
        return
    settings["mcpServers"][SERVER] = server
    content = json.dumps(settings, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".bim-") as work:
        pending = Path(work) / path.name
        pending.write_text(content, encoding="utf-8")
        if os.name != "nt":
            pending.chmod(0o600)
        if before is None:
            os.link(pending, path)
        elif path.is_symlink() or path.read_bytes() != before:
            raise ValueError("Assistant settings changed. Retry the connection.")
        else:
            os.replace(pending, path)


def client_settings(client):
    if client == "cursor":
        return Path.home() / ".cursor" / "mcp.json"
    if client == "claude-desktop":
        return mcp.agent_settings_root().parent / "Claude" / "claude_desktop_config.json"
    return None


def registration_command(client, launcher, program):
    if launcher is not None:
        cli = launcher.with_name("launcher-cli.exe" if os.name == "nt" else "launcher-cli")
        if cli.is_file():
            return [str(cli), "connect", client]
        if not launcher.is_file():
            raise ValueError("The OpenAEC launcher is temporarily unavailable.")
        return [str(launcher), "--cli", "connect", client]
    if client == "codex":
        return [client, "mcp", "add", SERVER, "--", *program]
    separator = ["--"] if client == "claude" else []
    return [client, "mcp", "add", "--scope", "user", SERVER, *separator, *program]


def connect(cli, client, dry_run):
    if client is None:
        detected = [name for name, keys in MARKERS.items() if any(os.getenv(k) for k in keys)]
        if len(detected) == 1:
            client = detected[0]
    program = [str(cli), "mcp"]
    if os.name == "nt" or not os.access(cli, os.X_OK):
        program.insert(0, sys.executable)
    server = {"command": program[0], "args": program[1:]}
    if client not in MARKERS:
        print("Use bim-cli connect with one of " + ", ".join(MARKERS), file=sys.stderr)
        print(json.dumps({"mcpServers": {SERVER: server}}), file=sys.stderr)
        return 2
    choice, launcher = mcp.agent_configuration(mcp.agent_settings_root())
    if choice is not None and not choice["allow"]:
        raise ValueError("Automation disabled in the OpenAEC agent settings. Only the user can enable it.")
    path = None if launcher else client_settings(client)
    if path is not None:
        if dry_run:
            print(json.dumps({"path": str(path), "mcpServers": {SERVER: server}}))
            return 0
        save_registration(path, server)
    else:
        command = registration_command(client, launcher, program)
        if dry_run:
            print(json.dumps({"command": command}))
            return 0
        executable = shutil.which(command[0])
        if not executable:
            raise ValueError(f"Cannot find {command[0]}. Check your installation.")
        result = subprocess.run([executable, *command[1:]], check=False)
        if result.returncode:
            raise ValueError(f"Registration failed for {client}. Check the existing connection.")
    print(f"Connected {client}. Start a new assistant session for bim_command_search and bim_command_run.")
    print("Use bim-cli run for a private model or bim-cli send for the open editor.")
    return 0
