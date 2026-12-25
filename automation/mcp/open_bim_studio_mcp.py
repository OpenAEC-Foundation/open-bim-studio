#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""MCP server for Open BIM Studio: an AI assistant drives the modeller.

The modeller serves its automation API (`bim_api.dl`) through a folder: this
server publishes UTF-8 requests and reads JSON responses under an OS-owned
transport lock. MCP uses newline-delimited JSON-RPC 2.0 over stdio. Windows
capture/input needs only the Python standard library; Linux screenshots need
python-xlib and Pillow.

Two ways to reach a modeller:

- `launch` opens a visible native Windows app, or a nested Linux X server
  (Xephyr). Override the binary with OPEN_BIM_STUDIO_BINARY.
- `connect` attaches to a modeller someone started with `--api FOLDER`, or
  in which Collaborate > Automation > API / MCP was switched on (the folder
  is then `open-bim-studio-api` in the directory the modeller runs in).
- `--api-folder FOLDER` or OPEN_BIM_STUDIO_API_FOLDER configures that folder
  at startup without a separate connect call; `--pid` selects the Windows app.

Register it with an MCP client, for example in Claude Code:

    claude mcp add open-bim-studio -- python3 /path/to/open_bim_studio_mcp.py
"""
from __future__ import annotations

import argparse
from collections import Counter
import base64
import errno
from contextlib import contextmanager
from contextvars import ContextVar
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import quote

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "open-bim-studio", "version": "0.1.0"}
WINDOW_NAMES = ("Open BIM Studio", "BIM slice")


def read_transport_text(path: Path, deadline: float) -> str:
    """On Windows a renamed file can be visible before its handle is released."""
    while True:
        try:
            return path.read_bytes().decode("utf-8")
        except PermissionError as exc:
            # The CRT reports a sharing violation as EACCES without a winerror.
            # Only retry this read, within the original request's time budget.
            if (sys.platform != "win32" or exc.errno != errno.EACCES
                    or getattr(exc, "winerror", None) not in (None, 32, 33)
                    or time.monotonic() + .005 >= deadline):
                raise
            time.sleep(.005)


@contextmanager
def folder_transaction(folder: Path, timeout: float):
    """OS-owned lock shared by HTTP/MCP processes; automatically released on exit/crash."""
    with (folder / "transport.lock").open("a+b") as lock:
        if lock.seek(0, os.SEEK_END) == 0:
            lock.write(b"\0")
            lock.flush()
        deadline = time.monotonic() + timeout
        if sys.platform == "win32":
            import msvcrt

            def acquire():
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)

            def release():
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            def release():
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        while True:
            try:
                acquire()
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise ToolError("another API client is busy; no turn at the native request slot")
                time.sleep(.02)
        try:
            yield
        finally:
            release()


class Modeller:
    """The modeller this server drives: its API folder, its display and,
    when this server started it, its processes."""

    def __init__(self) -> None:
        self.folder: Path | None = None
        self.display: str | None = os.environ.get("DISPLAY")
        self.processes: list[subprocess.Popen] = []
        self.modeller: subprocess.Popen | None = None
        self.log: Path | None = None
        self.counter = 0
        self.pid: int | None = None
        self.binary: str | None = None
        self.ui = None
        self.request_lock = threading.RLock()

    # -- reaching it ---------------------------------------------------
    def connect(self, folder: str, display: str | None = None, pid: int | None = None) -> dict:
        path = Path(folder).expanduser().resolve()
        if not path.is_dir():
            raise ToolError(f"no API folder at {path}: start the modeller with --api {path}, "
                            "or switch on Collaborate > Automation > API / MCP")
        if self.modeller is not None and self.modeller.poll() is None and path != self.folder:
            raise ToolError("close the modeller this server launched before connecting to another API folder")
        self.folder = path
        if self.modeller is None:
            self.pid, self.binary, self.ui = pid, None, None
        if display:
            self.display = display
        return self.request("ping")

    def launch(self, binary: str | None, display: str | None, example: bool,
               width: int, height: int) -> dict:
        binary = binary or os.environ.get("OPEN_BIM_STUDIO_BINARY") or shutil.which("open-bim-studio")
        if not binary or not Path(binary).expanduser().exists():
            raise ToolError("no modeller binary: give `binary` or set OPEN_BIM_STUDIO_BINARY")
        # The modeller runs in a folder of its own, so a relative path is made absolute here.
        binary = str(Path(binary).expanduser().resolve())
        if self.modeller is not None and self.modeller.poll() is None:
            raise ToolError("this server already launched a modeller; close it before launching another")
        self.close()
        windows = sys.platform == "win32"
        display = None if windows else display or os.environ.get("OPEN_BIM_STUDIO_DISPLAY") or ":97"
        work = Path(tempfile.mkdtemp(prefix="open-bim-studio-mcp-"))
        folder = work / "api"
        folder.mkdir()
        if not windows and not Path(f"/tmp/.X11-unix/X{display.lstrip(':')}").exists():
            if not shutil.which("Xephyr"):
                raise ToolError("Xephyr is not installed; give the display of a running X server")
            self.processes.append(subprocess.Popen(
                ["Xephyr", display, "-screen", f"{width}x{height}", "-ac", "-br", "-noreset"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            time.sleep(1.5)
        environment = dict(os.environ)
        if not windows:
            environment["DISPLAY"] = display
        elif not environment.get("OPEN_BIM_STUDIO_HOME"):
            home = Path(binary).parent
            if (home / "fonts").is_dir() and (home / "shaders").is_dir():
                environment["OPEN_BIM_STUDIO_HOME"] = str(home)
        arguments = [binary] + (["--example"] if example else []) + ["--api", str(folder)]
        # The modeller's output goes to a log, to say why it stopped.
        self.log = work / "modeller.log"
        with open(self.log, "wb") as log:
            self.modeller = subprocess.Popen(arguments, cwd=str(Path(binary).parent if windows else work), env=environment,
                                             stdout=log, stderr=subprocess.STDOUT,
                                             creationflags=0x08000000 if windows else 0)
        self.processes.append(self.modeller)
        self.folder = folder
        self.display = display
        self.pid, self.binary, self.ui = self.modeller.pid, binary, None
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            try:
                return self.request("ping", timeout=2.0)
            except ToolError:
                self.check_running()
                time.sleep(0.5)
        raise ToolError(f"the modeller started but its API did not answer within 60 s (log: {self.log})")

    def check_running(self) -> None:
        """Fails at once when the modeller this server launched has stopped."""
        if self.modeller is None or self.modeller.poll() is None:
            return
        tail = ""
        if self.log is not None and self.log.exists():
            lines = self.log.read_text(encoding="utf-8", errors="replace").splitlines()
            tail = "\n".join(line for line in lines[-8:] if "DRI3" not in line)
        message = f"the modeller stopped (exit code {self.modeller.returncode})"
        if tail:
            message += ":\n" + tail
        if "shader" in tail or "font" in tail:
            message += ("\nA modeller built in a tree finds its fonts and shaders through "
                        "OPEN_BIM_STUDIO_HOME (fonts/, shaders/).")
        raise ToolError(message)

    def close(self) -> None:
        for process in reversed(self.processes):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
        self.processes.clear()
        self.modeller = None
        self.folder, self.pid, self.binary, self.ui = None, None, None, None

    # -- the API ---------------------------------------------------------
    def request(self, verb: str, *arguments: object, timeout: float = 15.0) -> dict:
        with self.request_lock:
            if self.folder is None:
                raise ToolError("not connected: call `launch` or `connect` first")
            with folder_transaction(self.folder, timeout):
                return self._request(verb, *arguments, timeout=timeout)

    def _request(self, verb: str, *arguments: object, timeout: float = 15.0) -> dict:
        if self.folder is None:
            raise ToolError("not connected: call `launch` or `connect` first")
        self.counter += 1
        request_id = f"{os.getpid()}-{self.counter}"
        lines = [request_id, verb] + [str(argument) for argument in arguments]
        if any("\n" in line or "\r" in line for line in lines):
            raise ToolError("API arguments must each be a single line")
        response = self.folder / "response"
        if response.exists():
            response.unlink()
        temporary = self.folder / "request.tmp"
        temporary.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        os.replace(temporary, self.folder / "request")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.check_running()
            if response.exists():
                text = read_transport_text(response, deadline)
                first, _, body = text.partition("\n")
                if first.strip() == request_id:
                    response.unlink()
                    answer = json.loads(body)
                    if not answer.get("ok", False):
                        raise ToolError(answer.get("error", "the modeller refused"))
                    return answer
                # A previous timed-out request may still finish. Consume its stale
                # answer so Windows rename can publish the response we are awaiting.
                response.unlink(missing_ok=True)
            time.sleep(0.02)
        raise ToolError(f"no answer to '{verb}' within {timeout:.0f} s (is the modeller running?)")

    # -- the screen --------------------------------------------------------
    def window(self, pid: int | None = None):
        if sys.platform != "win32":
            raise ToolError("native UI control is supported on Windows; use model API tools on other platforms")
        if self.pid is not None and self.modeller is not None and pid not in (None, self.pid):
            raise ToolError("UI is bound to the modeller this server launched")
        from windows_ui import WindowsUI
        if self.ui is None:
            self.ui = WindowsUI(self.pid, self.binary)
        self.ui.bind(pid)
        return self.ui

    def screenshot(self, whole_screen: bool) -> bytes:
        if sys.platform == "win32":
            if whole_screen:
                raise ToolError("Windows screenshots are restricted to the bound app client area")
            return self.window().screenshot()
        try:
            from Xlib import X, display as xdisplay
            from PIL import Image
        except ImportError as missing:
            raise ToolError(f"screenshots need python-xlib and Pillow ({missing})")
        connection = xdisplay.Display(self.display)
        root = connection.screen().root
        target = root
        if not whole_screen:
            found = find_window(root)
            if found is None:
                connection.close()
                raise ToolError("no modeller window on the selected X display")
            target = found
        geometry = target.get_geometry()
        raw = target.get_image(0, 0, geometry.width, geometry.height, X.ZPixmap, 0xFFFFFFFF)
        image = Image.frombytes("RGB", (geometry.width, geometry.height), raw.data, "raw", "BGRX")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        connection.close()
        return buffer.getvalue()


def find_window(root):
    pending = [root]
    while pending:
        window = pending.pop()
        try:
            name = window.get_wm_name()
        except Exception:
            name = None
        if name and any(wanted in str(name) for wanted in WINDOW_NAMES):
            return window
        try:
            pending.extend(window.query_tree().children)
        except Exception:
            pass
    return None


class ToolError(Exception):
    pass


class ModelSession:
    """One private editor for a batch or the lifetime of a command server."""

    def __init__(self, command=None):
        self.command = command
        self.folder_limits = {}
        self.request_lock = threading.RLock()
        self.process = None
        self.closed = False
        self.has_edits = False

    @staticmethod
    def native_command():
        binary = os.environ.get("OPEN_BIM_STUDIO_BINARY") or shutil.which("open-bim-studio")
        if not binary:
            raise ToolError("Set OPEN_BIM_STUDIO_BINARY to Studio with --model-stdio support")
        path = Path(binary).expanduser().resolve()
        # Older packages ignore unknown flags and may open a desktop window.
        import mmap
        with path.open("rb") as stream:
            if path.stat().st_size:
                with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as image:
                    if image.find(b"--model-stdio") >= 0:
                        return [str(path), "--model-stdio"]
        raise ToolError("This Studio binary lacks --model-stdio. Use --app with a running editor.")

    def close(self):
        with self.request_lock:
            if self.closed:
                return
            self.closed = True
            if self.process is not None:
                child = self.process
                try:
                    child.stdin.close()
                except OSError:
                    pass
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                child.stdout.close()

    def request(self, verb, *arguments, timeout=15):
        lines = ["0", verb, *map(str, arguments)]
        if any(c in line for line in lines for c in "\r\n\0\x1a"):
            raise ToolError("Each argument must be a single line of text")
        frame = ("\n".join(lines) + "\n").encode("utf-8")
        if len(frame) > 2**21:
            raise ToolError("Model request exceeds 2 MiB")
        with self.request_lock:
            if self.closed:
                raise ToolError("The model session is closed. Start a new session.")
            if self.process is None:
                self.process = subprocess.Popen(
                    self.command or self.native_command(),
                    env={**os.environ, "OPEN_BIM_STUDIO_MODEL_COPY": "1"},
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
            child = self.process
            timer = threading.Timer(timeout, child.kill)
            timer.daemon = True
            timer.start()
            try:
                child.stdin.write(frame + b"\0")
                child.stdin.flush()
                answer = json.loads(child.stdout.readline())
                if not isinstance(answer, dict) or type(answer.get("ok")) is not bool:
                    raise ValueError("invalid reply")
            except (OSError, ValueError) as exc:
                self.close()
                raise ToolError("Model session closed after a timeout, invalid reply or exit") from exc
            finally:
                timer.cancel()
            if not answer["ok"]:
                raise ToolError(answer.get("error", "the modeller refused"))
            # Track native operations too, including legacy callers. Unknown
            # verbs conservatively protect the session. Exporting a copy and
            # undoing an edit must never discard the original undo/redo history.
            if verb not in {"state", "elements", "properties", "types", "systemtypes", "options",
                            "ifcexport", "preview", "buttons", "schedule", "select", "ifcxopen", "ifcxcopy", "ping"}:
                self.has_edits = True
            return answer


def agent_settings_root(platform=sys.platform, environment=os.environ):
    if platform == "win32":
        return Path(environment["APPDATA"]) / "OpenAEC"
    if platform == "darwin":
        return Path(environment["HOME"]) / "Library/Application Support/OpenAEC"
    config = environment.get("XDG_CONFIG_HOME")
    return (Path(config) if config else Path(environment["HOME"]) / ".config") / "openaec"


def unique_agent_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("ambiguous settings")
    return result


def read_agent_settings(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        if path.is_symlink():
            raise ValueError("broken settings link")
        return None
    data = json.loads(text, object_pairs_hook=unique_agent_fields)
    if not isinstance(data, dict):
        raise ValueError("invalid agent settings")
    return data


def validate_agent_choice(choice):
    if not isinstance(choice, dict) or type(choice.get("allow")) is not bool:
        raise ValueError("missing agent switch")
    if choice.get("whenAppClosed", "launch") not in ("launch", "headless", "error"):
        raise ValueError("invalid session choice")
    if any(not isinstance(choice.get(field, ""), str) for field in ("readFolder", "writeFolder")):
        raise ValueError("invalid folder choice")


def agent_configuration(root):
    """Return the effective policy and the launcher managing it, if present."""
    if not root.is_absolute():
        raise ValueError("missing absolute settings path")
    own = read_agent_settings(root / "bim" / "agents.json")
    if own is not None:
        validate_agent_choice(own)
    path = root / "launcher" / "agents.json"
    shared = read_agent_settings(path)
    if shared is not None:
        program, apps = shared.get("launcher"), shared.get("apps")
        if (type(shared.get("version")) is not int or shared["version"] != 1
                or not isinstance(program, str) or not Path(program).is_absolute()
                or not isinstance(apps, dict)):
            raise ValueError("invalid launcher settings")
        for choice in apps.values():
            validate_agent_choice(choice)
        # Keep the choice in force during a launcher update.
        if "bim" in apps and (time.time() - path.stat().st_mtime <= 600 or Path(program).exists()):
            return apps["bim"], Path(program)
    return own, None


def agent_choice(root):
    """Call for every operation. No file means the existing local behaviour."""
    return agent_configuration(root)[0]


def check_agent_choice(editor, *, launch=False):
    try:
        choice = agent_choice(agent_settings_root())
    except (OSError, KeyError, ValueError, RecursionError) as exc:
        raise ToolError("Automation disabled. Check the OpenAEC agent settings.") from exc
    if choice is not None and not choice["allow"]:
        raise ToolError("Automation disabled in the OpenAEC agent settings.")
    if isinstance(editor, ModelSession) and editor.folder_limits:
        # A caller may choose temporary roots when there is no policy. With
        # a policy they can only narrow an existing grant, on every request.
        scoped = dict(choice) if choice is not None else {"allow": True}
        for field, root in editor.folder_limits.items():
            if not root.is_dir() or root.resolve(strict=True) != root:
                raise ToolError(f"The selected {field} changed.")
            if choice is not None:
                granted = configured_folder(choice, field)
                if granted is None or not root.is_relative_to(granted):
                    raise ToolError(f"The selected {field} is outside the configured folder.")
            scoped[field] = str(root)
        choice = scoped
    if choice is None:
        return None
    if launch and choice.get("whenAppClosed") == "headless":
        raise ToolError("A private session is configured. Use bim-cli mcp without an API folder.")
    if (launch or isinstance(editor, ModelSession)) and choice.get("whenAppClosed") == "error":
        raise ToolError("Open Studio and use --app. The settings require a running editor.")
    return choice


def configured_folder(choice, field):
    """Report only available absolute directories, never an implicit cwd."""
    raw = (choice or {}).get(field, "")
    path = Path(raw)
    if not path.is_absolute() or any(c in raw for c in "\r\n\0"):
        return None
    try:
        folder = path.resolve(strict=True)
        return folder if folder.is_dir() else None
    except (OSError, ValueError, RuntimeError):
        return None


def app_folders(_arguments):
    choice = check_agent_choice(current_modeller())
    return text_result({field: str(configured_folder(choice, field) or "")
                        for field in ("readFolder", "writeFolder")})


def workspace_path(raw, suffixes, field, *, require_grant):
    """Check the selected path against the current read or write grant."""
    choice = check_agent_choice(current_modeller())
    if choice is None and not require_grant:
        # Preserve the stand-alone desktop tools when no settings exist.
        return raw
    root = configured_folder(choice, field)
    if root is None:
        raise ToolError(f"Choose an existing {field} in the OpenAEC agent settings.")
    target = Path(raw)
    if (not target.is_absolute() or ".." in target.parts or root not in target.parents
            or target.suffix.lower() not in suffixes or any(c in raw for c in "\r\n\0\x1a")):
        raise ToolError(f"Choose an absolute path inside {field}.")
    if sys.platform == "win32":
        # Python 3.13 moved reserved-name checks from pathlib to os.path.
        if hasattr(os.path, "isreserved"):
            reserved = os.path.isreserved(target)
        else:
            reserved = any(":" in part or part.endswith((" ", ".")) or Path(part).is_reserved()
                           for part in target.parts[1:])
        if reserved:
            raise ToolError(f"Choose a regular file name inside {field}.")
    try:
        parent = target.parent.resolve(strict=True)
        if not parent.is_dir() or (parent != root and root not in parent.parents):
            raise ToolError(f"The selected directory must be inside {field}.")
        target = parent / target.name
        try:
            info = target.lstat()
        except FileNotFoundError:
            if field == "readFolder":
                raise ToolError("Choose an existing .ifcx file in readFolder.") from None
            return str(target)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ToolError(f"Choose a regular file without links inside {field}.")
    except (OSError, ValueError, RuntimeError) as exc:
        raise ToolError(f"Choose an accessible path inside {field}.") from exc
    return str(target)


def workspace_output(raw, suffixes, *, require_grant=False):
    return workspace_path(raw, suffixes, "writeFolder", require_grant=require_grant)


def replaceable_session():
    editor = current_modeller()
    if not isinstance(editor, ModelSession) or editor.closed:
        raise ToolError("This command requires a private model session.")
    if editor.has_edits:
        raise ToolError("This session has edit history. Save a copy and start a fresh private session.")
    return editor


@contextmanager
def replacement_model(editor):
    """Keep the original process until the replacement passes every check."""
    candidate = ModelSession(editor.command)
    try:
        yield candidate
        check_agent_choice(editor)
        if candidate.process is None or candidate.process.poll() is not None:
            raise ToolError("The replacement model process is unavailable.")
        editor.process, candidate.process = candidate.process, editor.process
    finally:
        candidate.close()


def new_model(_arguments):
    editor = replaceable_session()
    with replacement_model(editor) as candidate:
        state = candidate.request("state")
        if not state.get("levels") or any(state.get(field) != 0 for field in
                                          ("walls", "slabs", "systems", "linears", "openings", "grids")):
            raise ToolError("The editor did not start with a blank model.")
    return text_result(state)


def open_existing_ifcx(arguments):
    """Adopt a validated copy without discarding existing work."""
    editor = replaceable_session()

    def selected():
        return Path(workspace_path(arguments["path"], (".ifcx",), "readFolder", require_grant=True))

    source = selected()
    info = source.lstat()

    def check_source(current):
        if (not stat.S_ISREG(current.st_mode) or current.st_nlink != 1
                or not os.path.samestat(info, current) or current.st_size != info.st_size
                or current.st_mtime_ns != info.st_mtime_ns):
            raise ToolError("The selected source file changed during open.")

    # The window's native opener cleans up stale save files next to its input.
    # Isolate that operation from the read-only folder and use the exact bytes
    # read from a regular file, even if a directory entry changes meanwhile.
    with replacement_model(editor) as candidate:
        with tempfile.TemporaryDirectory(prefix="studio-read-") as folder:
            staged = Path(folder).resolve(strict=True) / "source.ifcx"
            if os.name == "nt" and not str(staged).isascii():
                raise ToolError("On Windows, file.open requires an ASCII temporary directory path.")
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            with os.fdopen(os.open(source, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
                check_source(os.fstat(stream.fileno()))
                check_source(selected().lstat())
                # The native reader inflates gzip. A subsequent unchanged save
                # would then silently write different bytes.
                if stream.peek(2).startswith(b"\x1f\x8b"):
                    raise ToolError("file.open requires an uncompressed .ifcx file.")
                with staged.open("xb") as output:
                    shutil.copyfileobj(stream, output)
                check_source(os.fstat(stream.fileno()))
            check_source(selected().lstat())
            reply = candidate.request("ifcxopen", staged, timeout=120.0)
            if reply.get("opened") is not True:
                raise ToolError("The editor could not open this IFCX file.")
        check_source(selected().lstat())
    return text_result({"ok": True, "path": str(source)})


def write_private_copy(editor, staged):
    """Keep narrow Windows filenames away from the editor's C file API."""
    if os.name == "nt" and not str(staged).isascii():
        # Only the basename enters the export ID. Use a reversible name for
        # non-ASCII characters, without changing any bytes of an opened file.
        with tempfile.TemporaryDirectory(prefix="studio-write-") as work:
            local = Path(work).resolve(strict=True) / quote(staged.name, safe=" .-_")
            if not str(local).isascii():
                raise ToolError("On Windows, file.save requires an ASCII temporary directory path.")
            reply = editor.request("ifcxcopy", local, timeout=120.0)
            if reply.get("copy") is not True:
                raise ToolError("Studio did not write the requested IFCX copy.")
            if Path(workspace_output(str(staged), (".ifcx",), require_grant=True)) != staged:
                raise ToolError("The staging directory changed during the save.")
            with local.open("rb") as source, staged.open("xb") as destination:
                shutil.copyfileobj(source, destination)
    else:
        reply = editor.request("ifcxcopy", staged, timeout=120.0)
        if reply.get("copy") is not True:
            raise ToolError("Studio did not write the requested IFCX copy.")


def save_new_ifcx(arguments):
    """Export a new file from a private editor without replacing an existing entry."""
    editor = current_modeller()
    if not isinstance(editor, ModelSession):
        raise ToolError("file.save currently requires a private model session.")
    target = Path(workspace_output(arguments["path"], (".ifcx",), require_grant=True))
    if target.exists():
        raise ToolError("Choose a new .ifcx file. The destination already exists.")
    # Keep the real file name for the IFCX header. Put staging on the target
    # filesystem and never pass the final output path to the native writer.
    with tempfile.TemporaryDirectory(prefix=".studio-", dir=target.parent) as folder:
        staged = Path(folder) / target.name
        # A launcher may change the grant while the temporary directory is
        # being created. Reject a redirected directory before writing to it.
        if (staged.parent.parent != target.parent
                or Path(workspace_output(str(staged), (".ifcx",), require_grant=True)) != staged):
            raise ToolError("The staging directory changed before the save.")
        write_private_copy(editor, staged)
        if (Path(workspace_output(str(staged), (".ifcx",), require_grant=True)) != staged
                or not staged.is_file() or not staged.stat().st_size):
            raise ToolError("Studio did not write the requested IFCX copy.")
        verified = workspace_output(str(target), (".ifcx",), require_grant=True)
        if Path(verified) != target:
            raise ToolError("The destination changed during the save.")
        try:
            # One atomic create-if-absent operation, even if a different
            # application wrote that name during the export.
            os.link(staged, target)
        except FileExistsError as exc:
            raise ToolError("Choose a new .ifcx file. The destination already exists.") from exc
    return text_result({"ok": True, "path": str(target)})


MODELLER = Modeller()
ACTIVE_MODELLER = ContextVar("open_bim_studio_modeller", default=None)


def current_modeller():
    return ACTIVE_MODELLER.get() or MODELLER


def number(value: object, name: str) -> float:
    try:
        result = float(value)
        if not math.isfinite(result):
            raise ValueError()
        return result
    except (TypeError, ValueError):
        raise ToolError(f"`{name}` must be a number")


def text_result(payload: object) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(payload, indent=1)}]}


# The tools: name -> (description, input schema, handler).
POINT = {"type": "number", "description": "metres, in the plan"}
TOOLS: dict[str, tuple[str, dict, object]] = {}


def tool(name: str, description: str, properties: dict | None = None, required: list[str] | None = None):
    def register(handler):
        schema = {"type": "object", "properties": properties or {}}
        if required:
            schema["required"] = required
        TOOLS[name] = (description, schema, handler)
        return handler
    return register


@tool("launch", "Start the modeller with its automation API on and connect to it. Windows opens a visible "
      "native app window; Linux uses a nested X server (Xephyr). A modeller not installed finds its fonts "
      "and shaders through the environment variable OPEN_BIM_STUDIO_HOME.",
      {"binary": {"type": "string", "description": "path to the modeller (default: OPEN_BIM_STUDIO_BINARY or open-bim-studio on PATH)"},
       "display": {"type": "string", "description": "X display, default :97"},
       "example": {"type": "boolean", "description": "open the example house (default true)"},
       "width": {"type": "integer", "description": "Linux nested display width"},
       "height": {"type": "integer", "description": "Linux nested display height"}})
def launch_tool(arguments: dict) -> dict:
    answer = current_modeller().launch(arguments.get("binary"), arguments.get("display"),
                             arguments.get("example", True), int(arguments.get("width", 1600)),
                             int(arguments.get("height", 1000)))
    return text_result({"connected": str(current_modeller().folder), "display": current_modeller().display, **answer})


@tool("connect", "Attach to a running modeller started with --api FOLDER (or with Collaborate > Automation > "
       "API / MCP switched on: FOLDER is open-bim-studio-api where it runs).",
      {"folder": {"type": "string"}, "display": {"type": "string", "description": "its Linux X display"},
       "pid": {"type": "integer", "description": "Windows app process id; required if multiple app windows exist"}},
      ["folder"])
def connect_tool(arguments: dict) -> dict:
    return text_result(current_modeller().connect(arguments["folder"], arguments.get("display"), arguments.get("pid")))


@tool("close", "Close the modeller (and its X server) this server launched.")
def close_tool(arguments: dict) -> dict:
    current_modeller().close()
    return text_result({"closed": True})


@tool("screenshot", "PNG of the app. Windows captures physical client pixels of its visible foreground window "
      "(including Vulkan), restores/focuses it and refuses an offscreen/covered window. Linux uses X11.",
      {"whole_screen": {"type": "boolean"}, "save_to": {"type": "string", "description": "also save the PNG here"}})
def screenshot_tool(arguments: dict) -> dict:
    path = arguments.get("save_to")
    if path:
        path = workspace_output(path, (".png",))
    png = current_modeller().screenshot(bool(arguments.get("whole_screen", False)))
    if path:
        # Capture may take long enough for the user to revoke access.
        output = workspace_output(path, (".png",))
        Path(output).expanduser().write_bytes(png)
    return {"content": [{"type": "image", "data": base64.b64encode(png).decode("ascii"), "mimeType": "image/png"}]}


@tool("ui_window", "Bind/inspect the native Windows app window. Refuses ambiguous windows; supply pid to choose. "
      "Returns screenshot/client pixel dimensions. UI tools focus this window and never target another process.",
      {"pid": {"type": "integer"}})
def ui_window_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window(arguments.get("pid")).info())


PIXEL = {"type": "integer", "description": "physical pixel relative to top left of app screenshot/client area"}


@tool("ui_click", "Click a visible UI control in the bound Windows app using screenshot/client pixels. "
      "Coordinates outside its client area and covered points are refused. Holds down 80 ms for native frame polling. "
      "For background model edits use click/create_*.",
      {"x": PIXEL, "y": PIXEL, "button": {"type": "string", "enum": ["left", "right", "middle"]},
       "count": {"type": "integer", "enum": [1, 2]}}, ["x", "y"])
def ui_click_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().click(arguments["x"], arguments["y"],
                       arguments.get("button", "left"), arguments.get("count", 1)))


@tool("ui_move", "Move the pointer for hover/snapping inside the bound Windows app, without clicking. "
      "Coordinates are screenshot/client pixels; refuses covered points and externally held mouse buttons.",
      {"x": PIXEL, "y": PIXEL}, ["x", "y"])
def ui_move_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().move(arguments["x"], arguments["y"]))


@tool("ui_drag", "Drag in the bound Windows app for box selection, pan or gizmos, using screenshot/client pixels. "
      "Validates both endpoints and path before pressing; releases the button on errors. Focus loss, movement "
      "or resize aborts the drag. No modifiers are injected; release physical modifiers/buttons first. "
      "steps defaults 12 (1..120); duration_ms defaults 180 (0..2000), plus an 80 ms initial hold.",
      {"from_x": PIXEL, "from_y": PIXEL, "to_x": PIXEL, "to_y": PIXEL,
       "button": {"type": "string", "enum": ["left", "middle", "right"]},
       "steps": {"type": "integer", "minimum": 1, "maximum": 120},
       "duration_ms": {"type": "integer", "minimum": 0, "maximum": 2000}},
      ["from_x", "from_y", "to_x", "to_y"])
def ui_drag_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().drag(arguments["from_x"], arguments["from_y"],
                       arguments["to_x"], arguments["to_y"], arguments.get("button", "left"),
                       arguments.get("steps", 12), arguments.get("duration_ms", 180)))


@tool("ui_key", "Press a key/chord in the bound Windows app, e.g. escape, enter, ctrl+z, shift+tab. "
      "Holds the chord 80 ms for native frame polling, then releases all keys. Focus is checked throughout. "
      "Desktop switching/system shortcuts are refused.",
      {"key": {"type": "string"}}, ["key"])
def ui_key_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().key(arguments["key"]))


@tool("ui_type", "Type Unicode text into the focused control of the bound Windows app. "
      "Use ui_click to focus a field, ui_type for its text, and ui_key for enter/tab.",
      {"text": {"type": "string"}}, ["text"])
def ui_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().type_text(arguments["text"]))


@tool("ui_scroll", "Scroll at client pixel x,y in the bound Windows app. Positive steps scroll up; negative down. "
      "One step is one Windows wheel notch; at most 100 per call.",
      {"x": PIXEL, "y": PIXEL, "steps": {"type": "integer"}}, ["x", "y", "steps"])
def ui_scroll_tool(arguments: dict) -> dict:
    return text_result(current_modeller().window().scroll(arguments["x"], arguments["y"], arguments["steps"]))


@tool("state", "The editor's state: tool, selection, message, active storey, element counts, undo steps.")
def state_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("state"))


@tool("elements", "The model's storeys, walls, linears, connections, slabs, building systems, openings, grids, stairs, spaces and dimensions with ids and geometry.")
def elements_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("elements"))


@tool("buttons", "Every ribbon button (tab, group, label, command-line key, command code); press one with `press_button`.")
def buttons_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("buttons"))


@tool("press_button", "Press the ribbon button whose label starts with `label` (e.g. 'Wall', 'Floor', "
      "'Building system', 'Align'), as a click on it would: the window runs it on its next frame, so the "
      "window's own commands (Tile, Export, panels) work too. 'Tab/Label' picks a label several tabs share "
      "('View/Detail', 'Sketch/Delete'). Answers after the window has run it (an export has written its "
      "file), with the state then and `pressed`; an error when the command reported 'Could not ...'.",
      {"label": {"type": "string"}}, ["label"])
def press_button_tool(arguments: dict) -> dict:
    # An export runs within the press; its answer waits for it.
    return text_result(current_modeller().request("ribbon", arguments["label"], timeout=120.0))


@tool("key", "Type a key or command code (as the keyboard would: 87 W, 256 Esc, 258 Tab, 257 Enter, 90 undo). "
      "Esc cancels what is under way and clears the selection; the tool returns to Select. "
      "A command of the window's own (2098 Export PDF, Tile) answers after the window has run it.",
      {"code": {"type": "integer"}}, ["code"])
def key_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("key", int(arguments["code"]), timeout=120.0))


@tool("click", "Click at plan point x, y (metres) with the active tool, as the mouse would.",
      {"x": POINT, "y": POINT}, ["x", "y"])
def click_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("click", number(arguments["x"], "x"), number(arguments["y"], "y")))


@tool("move_pointer", "Move the pointer to plan point x, y (metres) without clicking (previews, snaps).",
      {"x": POINT, "y": POINT}, ["x", "y"])
def pointer_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("pointer", number(arguments["x"], "x"), number(arguments["y"], "y")))


@tool("select", "Select element `id` (from `elements`). `also` adds further elements to the selection as "
      "Shift-clicking them would, in order: a steel connection takes its primary member as `id` and the "
      "secondary in `also`.",
      {"id": {"type": "integer"}, "also": {"type": "array", "items": {"type": "integer"}}}, ["id"])
def select_tool(arguments: dict) -> dict:
    further = [int(value) for value in arguments.get("also") or []]
    return text_result(current_modeller().request("select", int(arguments["id"]), *further))


@tool("properties", "The selection's properties panel rows: label, value and the code to set it (0: read only, "
      "-1: a heading).")
def properties_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("properties"))


@tool("set_property", "Type `value` into property `code` of the selection (as typing in the properties panel; "
      "a 'click' property takes no value). Lengths are in the project's length unit, as the panel shows "
      "them. Check tool.options and selection.inspect first. For a 2.8 m height, enter 2.8 in metres or 2800 in millimetres.",
      {"code": {"type": "integer"}, "value": {"type": "string"}}, ["code"])
def set_property_tool(arguments: dict) -> dict:
    code = int(arguments["code"])
    rows = current_modeller().request("properties").get("rows", [])
    if not any(int(row.get("code", 0)) == code for row in rows if int(row.get("code", 0)) > 0):
        raise ToolError(f"the selection has no property with code {code} (see `properties`)")
    extra = [arguments["value"]] if arguments.get("value") not in (None, "") else []
    return text_result(current_modeller().request("property", code, *extra))


def rectangle_arguments(arguments: dict) -> list[float]:
    return [number(arguments[key], key) for key in ("x1", "y1", "x2", "y2")]


RECTANGLE = {"x1": POINT, "y1": POINT, "x2": POINT, "y2": POINT}


@tool("create_wall", "A wall of the current wall type on the active storey from (x1, y1) to (x2, y2).",
      RECTANGLE, ["x1", "y1", "x2", "y2"])
def wall_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("wall", *rectangle_arguments(arguments)))


@tool("create_linear", "A column, beam or other linear element of the current linear type (see `use_profile` and "
      "`apply_type`) on the active storey along the axis (x1, y1, z1)-(x2, y2, z2), heights above the storey, "
      "its profile turned `turn` radians about the axis.",
      {"x1": POINT, "y1": POINT, "z1": POINT, "x2": POINT, "y2": POINT, "z2": POINT, "turn": {"type": "number"}},
      ["x1", "y1", "z1", "x2", "y2", "z2"])
def linear_tool(arguments: dict) -> dict:
    values = [number(arguments[key], key) for key in ("x1", "y1", "z1", "x2", "y2", "z2")]
    if arguments.get("turn") is not None:
        values.append(number(arguments["turn"], "turn"))
    return text_result(current_modeller().request("linear", *values))


@tool("use_linear_type", "Make the linear type of `role` (0 column, 1 beam, 2 frame, 4 pipe, 6 duct, 7 cable tray, "
      "8 pile), `width` by `depth` metres, round or rectangular, of `material`, the type `create_linear` draws; "
      "the model's own type when it has one such, else a new one. Answers the type's id.",
      {"role": {"type": "integer", "enum": [0, 1, 2, 4, 6, 7, 8]}, "width": {"type": "number"}, "depth": {"type": "number"},
       "round": {"type": "boolean"}, "material": {"type": "string"}}, ["role", "width", "depth"])
def linear_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request(
        "lineartype", int(arguments["role"]), number(arguments["width"], "width"), number(arguments["depth"], "depth"),
        1 if arguments.get("round") else 0, str(arguments.get("material") or "steel")))


@tool("use_profile", "Make the catalogue profile `name` (such as 'HEB 220' or 'SHS 80x80x4') a linear type of "
      "`role` (0 column, 1 beam, 8 pile) and the type `create_linear` draws; answers the type's id.",
      {"name": {"type": "string"}, "role": {"type": "integer", "enum": [0, 1, 8]}}, ["name"])
def profile_tool(arguments: dict) -> dict:
    name = arguments["name"]
    if not isinstance(name, str) or not name.strip():
        raise ToolError("`name` must be a nonblank string")
    return text_result(current_modeller().request("profile", name.strip(), int(arguments.get("role", 0))))


@tool("create_floor", "A floor slab over the rectangle (x1, y1)-(x2, y2) on the active storey.",
      RECTANGLE, ["x1", "y1", "x2", "y2"])
def slab_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("slab", *rectangle_arguments(arguments)))


@tool("create_building_system", "A building system (curtain wall, masonry, timber frame, ...) along "
      "(x1, y1)-(x2, y2), the storey's height, of type `type_index` (see `system_types`).",
      dict(RECTANGLE, type_index={"type": "integer"}), ["x1", "y1", "x2", "y2"])
def system_tool(arguments: dict) -> dict:
    values = rectangle_arguments(arguments)
    if arguments.get("type_index") is not None:
        values.append(int(arguments["type_index"]))
    return text_result(current_modeller().request("system", *values))


@tool("system_types", "The building system types of the library (index, name, group).")
def system_types_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("systemtypes"))


TYPE_TAB = {"type": "integer", "enum": list(range(9)),
            "description": "0 Wall, 1 Slab, 2 Roof, 3 Ceiling, 4 Column, 5 Beam, 6 Pile, 7 Opening, 8 Profiles"}
TYPE_ID = {"type": "integer", "description": "stable native type id returned by list_types/create_type"}


@tool("list_types", "Read the native IfcTypes library without placing instances. Optional tab filters the library; "
      "returns stable ids, IFC type classes, material, metre dimensions, layers and usage counts. "
      "Classification strings and project lengthUnit are included. Profiles also appear in their role tab.",
      {"tab": TYPE_TAB})
def list_types_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("types", *([arguments["tab"]] if "tab" in arguments else [])))


@tool("create_type", "Add an unused native type with editable defaults; returns id. No model instance is created. "
      "Profiles tab creates a plain Beam type; use its Beam tab (5) to edit it.", {"tab": TYPE_TAB}, ["tab"])
def create_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("typeadd", arguments["tab"]))


@tool("duplicate_type", "Duplicate a type's definition, layers, properties and classifications. Returns a new stable id; "
      "creates no occurrence. The source id must belong to tab.", {"tab": TYPE_TAB, "id": TYPE_ID}, ["tab", "id"])
def duplicate_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("typeduplicate", arguments["tab"], arguments["id"]))


@tool("set_type_field", "Edit an IfcTypes field directly by id, without selecting or placing an instance. "
      "Fields: 0 name, 1 material, 2 width or layer thickness, 3 depth or opening height, 4 opening sill, "
      "5 NL-SfB, 6 OmniClass, 16 opening frame (the margin the rough opening keeps beside and above). Numeric lengths use PROJECT units (lengthUnit 0 mm, 1 cm, 2 m); "
      "list_types dimensions are metres. layer is zero-based, defaults 0, and applies to planar types. "
      "Unsupported fields, invalid dimensions and stale ids are refused atomically.",
      {"tab": TYPE_TAB, "id": TYPE_ID, "field": {"type": "integer", "enum": list(range(7)) + [16]},
       "value": {"type": "string"}, "layer": {"type": "integer", "description": "zero-based layer index, default 0"}},
      ["tab", "id", "field", "value"])
def set_type_field_tool(arguments: dict) -> dict:
    extra = [arguments["layer"]] if "layer" in arguments else []
    return text_result(current_modeller().request("typeset", arguments["tab"], arguments["id"],
                       arguments["field"], arguments["value"], *extra))


@tool("apply_type", "Set the type as drawing default and apply it to the compatible current selection, "
      "as in the IfcTypes manager. An incompatible selection is retained; no occurrence is created.",
      {"tab": TYPE_TAB, "id": TYPE_ID}, ["tab", "id"])
def apply_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("typeapply", arguments["tab"], arguments["id"]))


@tool("delete_type", "Delete an unused native type by stable id. Refuses types referenced by model occurrences "
      "or assemblies; a successful deletion is undoable.", {"tab": TYPE_TAB, "id": TYPE_ID}, ["tab", "id"])
def delete_type_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("typedelete", arguments["tab"], arguments["id"]))


@tool("tool_options", "Read active tool, numeric input, project lengthUnit, orthoOn/orthoHeld, modify options "
      "(count/radial/sweep/copyMode/factor/radius/chamfer/axis) and snap label/point. Does not mutate model or tool state.")
def tool_options_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("options"))


@tool("create_grid", "Create a named grid line from (x1,y1) to (x2,y2), with vertical extents low/high. "
      "All coordinates are metres; returns its element id. Runs through the native model API without UI focus.",
      dict(RECTANGLE, name={"type": "string"}, low={"type": "number"}, high={"type": "number"}),
      ["name", "x1", "y1", "x2", "y2", "low", "high"])
def grid_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("grid", arguments["name"], *rectangle_arguments(arguments),
                       number(arguments["low"], "low"), number(arguments["high"], "high")))


@tool("place_view", "Place the plan, section or elevation named `view` on the sheet `sheet` (its number such as "
      "'A-101', or its name), centred x, y millimetres from the sheet's lower left corner. A view sits on one "
      "sheet. `view` may also name a schedule as the project browser does ('Doors and windows', 'Spaces', "
      "'Quantities'), which may stand on several sheets. Placed again on a sheet it stands on, a view or schedule "
      "moves there. Returns how many "
      "viewports the sheet then has.",
      {"sheet": {"type": "string"}, "view": {"type": "string"}, "x": {"type": "number"}, "y": {"type": "number"}},
      ["sheet", "view", "x", "y"])
def place_view_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("placeview", arguments["sheet"], arguments["view"],
                       number(arguments["x"], "x"), number(arguments["y"], "y")))


@tool("repeat_grid", "Repeat a grid by spacing pattern, e.g. '5000 3000 3x5400'. "
      "source is its numeric element id as a string or 'selected'. Optional unit_code: 0 mm, 1 cm, 2 m; "
      "otherwise the project length unit. Returns count/ids; one native undo step.",
      {"source": {"type": "string"}, "pattern": {"type": "string"},
       "unit_code": {"type": "integer", "enum": [0, 1, 2]}}, ["source", "pattern"])
def repeat_grid_tool(arguments: dict) -> dict:
    extra = [arguments["unit_code"]] if "unit_code" in arguments else []
    return text_result(current_modeller().request("gridrepeat", arguments["source"], arguments["pattern"], *extra))


@tool("set_cursor", "Set the model's 3D cursor to plan x,y in metres (z=0). "
      "Background native operation; state returns cursor3D [x,y,z].", {"x": POINT, "y": POINT}, ["x", "y"])
def cursor_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("cursor", number(arguments["x"], "x"), number(arguments["y"], "y")))


@tool("undo", "Undo one step.")
def undo_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("undo"))


@tool("redo", "Redo one step.")
def redo_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("redo"))


@tool("fit_view", "Fit the views to the model.")
def fit_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("fit"))


@tool("open_view", "Open the plan, section, elevation, 3D or schedule view named `name` (an elevation turns the 3D tab "
      "level toward its side; '3D' opens the 3D tab, see `orbit`), or the sheet so numbered or named, as its tab "
      "(as a click in the project browser), on the window's next frame.",
      {"name": {"type": "string"}}, ["name"])
def open_view_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("open", arguments["name"]))


@tool("run_sentence", "Run one sentence of the command line, in the same language the user types at the bottom "
      "left of the window, e.g. 'draw a wall from (0, 0) to (5, 0)', 'select the wall 12', "
      "'set the height of the selected wall to 3000', 'open the sheet \"A-101\"', 'export the sheet to PDF', "
      "'undo'. Points are (x, y) in metres (or with mm, cm, m); property values are in the project's length "
      "unit. Returns the result message; a sentence that is not understood is an error naming the closest one.",
      {"sentence": {"type": "string"}}, ["sentence"])
def run_sentence_tool(arguments: dict) -> dict:
    sentence = arguments["sentence"]
    if not isinstance(sentence, str) or not sentence.strip():
        raise ToolError("`sentence` must be a nonblank string")
    return text_result(current_modeller().request("run", sentence))


@tool("zoom_plan", "Show model point x, y (metres) at the centre of the plan, `scale` pixels to the metre. "
      "The same three numbers give the same picture, so plans can be compared pixel by pixel.",
      {"x": {"type": "number"}, "y": {"type": "number"}, "scale": {"type": "number"}}, ["x", "y", "scale"])
def zoom_plan_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("zoom", arguments["x"], arguments["y"], arguments["scale"]))


@tool("orbit", "Open the 3D view's tab and turn its camera: `yaw` degrees clockwise from north is the direction "
      "it looks toward (0 looks north from the south side, 90 east from the west side, 225 south-west from the "
      "north-east), `pitch` degrees down from level (negative looks up; at most 85 either way). The model is "
      "fitted in the view, so the same two numbers give the same picture; take a `screenshot` after it.",
      {"yaw": {"type": "number"}, "pitch": {"type": "number"}}, ["yaw", "pitch"])
def orbit_tool(arguments: dict) -> dict:
    return text_result(current_modeller().request("orbit", number(arguments["yaw"], "yaw"),
                                                  number(arguments["pitch"], "pitch")))


@tool("save", "Save the model to its file, as File > Save (Ctrl+S) does, on the window's next frame. "
      "With `path` it saves to that file instead, which becomes the model's own; no dialog opens. "
      "Answers once the file is written, with the saved `path`; an error ('Could not save ...') when it was not.",
      {"path": {"type": "string", "description": "Absolute .ifcx or .ifcxb path. Choose a new .ifcx beside a legacy .bim project."}}, [])
def save_tool(arguments: dict) -> dict:
    path = arguments.get("path", "")
    if path and (not path.lower().endswith((".ifcx", ".ifcxb")) or any(c in path for c in "\r\n\0")):
        raise ToolError("Choose an .ifcx or .ifcxb path. Preserve the original .bim or import file.")
    modeller = current_modeller()
    path = workspace_output(path, (".ifcx", ".ifcxb"))
    # A large model takes a while to write; the answer waits for it.
    return text_result(modeller.request("save", path, timeout=120.0) if path else modeller.request("save", timeout=120.0))


@tool("bending_schedule", "Write the reinforcement bending schedule (as E on Fabrication > Bending schedule does) "
      "to `path`.html and `path`.tsv, without the window; answers both paths and the number of rows.",
      {"path": {"type": "string", "description": "Absolute path without extension; default "
                "bim-bending-schedule in the modeller's working folder."}}, [])
def bending_schedule_tool(arguments: dict) -> dict:
    path = arguments.get("path", "")
    return text_result(current_modeller().request("bending", path) if path else current_modeller().request("bending"))


@tool("element_list", "Write the precast element list (piece marks, counts, sizes, concrete volume and weight, "
      "reinforcement weight, as Fabrication > Element list shows it) as CSV to `path`; answers the path.",
      {"path": {"type": "string", "description": "Absolute path of the CSV; default bim-element-list.csv in the "
                "modeller's working folder."}}, [])
def element_list_tool(arguments: dict) -> dict:
    path = arguments.get("path", "")
    return text_result(current_modeller().request("elementlist", path, timeout=120.0) if path
                       else current_modeller().request("elementlist", timeout=120.0))


@tool("corbel", "Add, change, remove or list the corbels (consoles) cast with precast columns. A corbel is part "
      "of its column: its body, volume and piece mark. Omit `action` to list them.",
      {"action": {"type": "string", "description": "add, set, delete or list (default list)."},
       "id": {"type": "integer", "description": "add: the column's id; set and delete: the corbel's id."},
       "side": {"type": "integer", "description": "The column face: 0 +width axis, 1 +depth axis, 2 -width, 3 -depth."},
       "top": {"type": "number", "description": "Height of its top above the column's storey, metres."},
       "offset": {"type": "number", "description": "Along the face from its middle, metres (default 0)."},
       "width": {"type": "number", "description": "Width along the face, metres."},
       "depth": {"type": "number", "description": "How far it stands out of the face, metres."},
       "height": {"type": "number", "description": "Its depth at the face, metres."},
       "tip": {"type": "number", "description": "Its depth at its outer end, metres (default its height)."}}, [])
def corbel_tool(arguments: dict) -> dict:
    action = arguments.get("action", "list")
    if action == "list":
        return text_result(current_modeller().request("corbels"))
    if action == "delete":
        return text_result(current_modeller().request("corbeldelete", str(arguments["id"])))
    verb = "corbel" if action == "add" else "corbelset"
    height = float(arguments["height"])
    values = [arguments["id"], arguments.get("side", 0), arguments["top"], arguments.get("offset", 0.0),
              arguments["width"], arguments["depth"], height, arguments.get("tip", height)]
    return text_result(current_modeller().request(verb, *[str(v) for v in values]))


@tool("precast_flight", "Make a straight stair a monolithic precast concrete flight (one solid element: steps on a "
      "waist slab, nibs at its ends), with precast landings below and above it as separate pieces when their "
      "lengths are above 0, and its reinforcement. Without lengths the landings fill the voids the stair starts "
      "in and rises into (as the Precast flight button does). The stair goes; the flight's id and the landings' "
      "lengths are returned.",
      {"stair": {"type": "integer", "description": "The stair's id."},
       "below": {"type": "number", "description": "The landing below the flight, its length in metres (0 none)."},
       "above": {"type": "number", "description": "The landing above the flight, its length in metres (0 none)."}},
      ["stair"])
def precast_flight_tool(arguments: dict) -> dict:
    if "below" not in arguments and "above" not in arguments:
        return text_result(current_modeller().request("precastflight", str(arguments["stair"])))
    return text_result(current_modeller().request("precastflight", str(arguments["stair"]),
                                                  str(arguments.get("below", 0.0)), str(arguments.get("above", 0.0))))


# The tab codes of `ui/panels/bim_ui.dl`; the discipline (Discipline menu) decides which of them show.
RIBBON_TABS = ("Home", "MEP", "Sketch", "Modify", "View", "Model", "Collaborate", "Concrete+Rebar",
               "Structural Steel", "Wood/Steel Framing", "Fabrication", "Structural", "IFC")


@tool("ribbon_tab", "Show ribbon tab `index` (0 Home, 1 MEP, 2 Sketch, 3 Modify, 4 View, 5 Model, "
      "6 Collaborate, 7 Concrete+Rebar, 8 Structural Steel, 9 Wood/Steel Framing, 10 Fabrication, "
      "11 Structural, 12 IFC).", {"index": {"type": "integer"}}, ["index"])
def tab_tool(arguments: dict) -> dict:
    index = int(arguments["index"])
    if not 0 <= index < len(RIBBON_TABS):
        raise ToolError(f"no ribbon tab {index}: the tabs are 0 to {len(RIBBON_TABS) - 1}")
    return text_result({**current_modeller().request("tab", index), "tab": RIBBON_TABS[index]})


def app_screenshot(_arguments):
    # Check that the editor is reachable before asking for the app window.
    # Neither a desktop capture nor an arbitrary output path is a command.
    current_modeller().request("ping")
    image = screenshot_tool({})["content"][0]
    return text_result({"mimeType": image["mimeType"], "data": image["data"]})


def document_preview(_arguments):
    """Return Studio's own vector recording without opening a display or file."""
    editor = current_modeller()
    if not isinstance(editor, ModelSession):
        raise ToolError("A plan preview requires a private model session.")
    reply = editor.request("preview")
    svg = reply.get("svg")
    if not isinstance(svg, str) or not svg.startswith("<svg ") or not svg.rstrip().endswith("</svg>"):
        raise ToolError("Studio returned no SVG plan.")
    if "<image " in svg:
        raise ToolError("This plan includes images that cannot be shared in a vector preview.")
    return text_result({"mimeType": "image/svg+xml", "storeyId": reply.get("storeyId"),
                        "data": base64.b64encode(svg.encode("utf-8")).decode("ascii")})


def export_ifc(arguments):
    """Return a STEP exchange document without writing a file on the server."""
    editor = current_modeller()
    if not isinstance(editor, ModelSession):
        raise ToolError("IFC export requires a private model session.")
    requested = arguments.get("schema", "IFC4")
    result = editor.request("ifcexport", requested, timeout=120.0)
    schema = "IFC4X3_ADD2" if requested == "IFC4.3" else requested
    step = result.get("step")
    if (result.get("schema") != schema or not isinstance(step, str) or not step.startswith("ISO-10303-21;")
            or f"FILE_SCHEMA(('{schema}'));" not in step or not step.rstrip().endswith("END-ISO-10303-21;")):
        raise ToolError("Studio returned an incomplete or mismatched IFC exchange document.")
    return text_result(result)


# Only these table identifiers may enter generated SQL. Column hints come
# from the connected engine, including for tables with no data rows.
SCHEDULE_TABLES = ("walls", "slabs", "columns", "beams", "openings", "spaces",
                   "types", "levels", "properties", "groups", "group_members")


def schedule_schema(arguments):
    editor = current_modeller()
    tables = {}
    for name in SCHEDULE_TABLES:
        if "table" in arguments and arguments["table"] != name:
            continue
        if tables:
            check_agent_choice(editor)  # run_commands checked the first request
        result = editor.request("schedule", f"SELECT * FROM {name} LIMIT 0")
        rows, header = result.get("rows"), result.get("csv")
        if (result.get("ok") is not True or type(rows) is not int or rows != 0
                or not isinstance(header, str)
                or not re.fullmatch(r"[a-z][a-z0-9_]*(?:,[a-z][a-z0-9_]*)*(?:\r?\n)?", header)):
            raise ToolError(f"Studio returned an invalid column header for {name}.")
        fields = header.rstrip("\r\n").split(",")
        if len(set(fields)) != len(fields):
            raise ToolError(f"Studio returned duplicate columns for {name}.")
        tables[name] = fields
    return text_result({"ok": True, "tables": tables})


def schedule_query(arguments):
    return text_result(current_modeller().request("schedule", arguments["sql"]))


def commands_from_tools(names):
    """Reuse the legacy tool contract only when its full schema is appropriate."""
    return {name: TOOLS[tool] for name, tool in names.items()}


# File commands require explicit grants and a private model session.
# Raw input, program launch and free-form sentences remain separate.
MODEL_COMMANDS = commands_from_tools({
    "document.inspect": "state", "document.elements": "elements",
    "selection.inspect": "properties", "selection.set": "select", "type.list": "list_types",
    "tool.options": "tool_options", "ribbon.buttons": "buttons",
    "system.types": "system_types",
})
MODEL_COMMANDS["document.preview"] = (
    "Render the active storey's plan as base64 SVG in a private model session. Includes the storeyId.",
    {"type": "object", "properties": {}}, document_preview,
)
MODEL_COMMANDS["ifc.export"] = (
    "Export the current private model as IFC STEP text in the response. No file is written.",
    {"type": "object", "properties": {"schema": {"type": "string", "default": "IFC4",
         "enum": ["IFC4", "IFC4.3", "IFC4X3_ADD2"], "description": "IFC release (default IFC4)"}}}, export_ifc,
)
MODEL_COMMANDS["app.folders"] = (
    "Show the configured readFolder and writeFolder. Empty values indicate no available grant.",
    {"type": "object", "properties": {}}, app_folders,
)
MODEL_COMMANDS["schedule.schema"] = (
    "List live SQL column names in table order, even on an empty model. Omit table to list all tables. "
    "Returns only column hints, without model values.",
    {"type": "object", "properties": {"table": {"type": "string", "enum": list(SCHEDULE_TABLES)}}},
    schedule_schema,
)
MODEL_COMMANDS["schedule.query"] = (
    "Run one read-only SELECT on " + ", ".join(SCHEDULE_TABLES) + ". "
    "Use schedule.schema for current columns, e.g. slabs.net_area, spaces.volume or openings.ifc_class. "
    "Optional single INNER JOIN on qualified IDs, e.g. FROM walls JOIN properties ON walls.id = properties.element_id. "
    "Returns rows and CSV text. Lengths are metres. IDs are text.",
    {"type": "object", "properties": {"sql": {"type": "string", "description": "single-line SELECT, up to 1024 UTF-8 bytes"}},
     "required": ["sql"]}, schedule_query,
)
EDIT_COMMANDS = commands_from_tools({
    "document.undo": "undo", "document.redo": "redo",
    "wall.create": "create_wall", "floor.create": "create_floor",
    "linear.create": "create_linear", "system.create": "create_building_system",
    "grid.create": "create_grid", "grid.repeat": "repeat_grid",
    "sheet.placeView": "place_view", "selection.property": "set_property", "type.create": "create_type",
    "type.duplicate": "duplicate_type", "type.field": "set_type_field",
    "type.apply": "apply_type", "type.delete": "delete_type",
    "linear.type": "use_linear_type", "linear.profile": "use_profile",
})
EDIT_COMMANDS["file.new"] = (
    "Start a blank model in a private session without edit history. Return the initial document state.",
    {"type": "object", "properties": {}}, new_model,
)
EDIT_COMMANDS["file.open"] = (
    "Open an existing IFCX from readFolder in a private session without edit history.",
    {"type": "object", "properties": {"path": {"type": "string", "description": "Absolute existing .ifcx file path"}},
     "required": ["path"]}, open_existing_ifcx,
)
EDIT_COMMANDS["file.save"] = (
    "Save a new IFCX copy from the private session in the configured writeFolder. Never replaces a file.",
    {"type": "object", "properties": {"path": {"type": "string", "description": "Absolute new .ifcx file path"}},
     "required": ["path"]}, save_new_ifcx,
)
SCREEN_COMMANDS = commands_from_tools({
    "view.fit": "fit_view", "view.open": "open_view",
    "view.zoom": "zoom_plan", "ribbon.tab": "ribbon_tab", "view.cursor": "set_cursor",
})
SCREEN_COMMANDS["app.screenshot"] = (
    "Capture the connected application window as base64 PNG data.",
    {"type": "object", "properties": {}}, app_screenshot,
)
COMMANDS = {**MODEL_COMMANDS, **EDIT_COMMANDS, **SCREEN_COMMANDS}
COMMAND_ALIASES = {"sheet.place_view": "sheet.placeView"}
RESOURCES = {
    "bim://document/preview": ("document.preview", "Current storey plan", "image/svg+xml"),
    "bim://document/elements": ("document.elements", "Model elements", "application/json"),
    "bim://selection/properties": ("selection.inspect", "Selected object properties", "application/json"),
    "bim://app/screenshot": ("app.screenshot", "Application window", "image/png"),
}


# Additional English terms for launcher discovery. Never include these in
# the compact MCP response. The registry remains the only source of actions.
KEYWORDS = {
    "document.inspect": "status overview project",
    "document.preview": "thumbnail vector floorplan",
    "document.elements": "inventory objects entities",
    "selection.inspect": "attributes details values",
    "type.list": "catalogue library templates",
    "system.types": "curtain facade recipes",
    "app.folders": "workspace paths directories permissions",
    "schedule.query": "sql report quantities storeys aggregate",
    "schedule.schema": "fields tables columns hints metadata",
    "ifc.export": "exchange buildingsmart coordination ifc4 ifc43",
    "file.new": "create empty project initialize",
    "file.open": "load read project ifcx",
    "file.save": "write persist export model ifcx",
    "document.undo": "revert back restore",
    "document.redo": "reapply forward repeat",
    "wall.create": "partition masonry erect",
    "floor.create": "slab deck storey",
    "linear.create": "girder joist strut",
    "system.create": "curtain facade cladding",
    "grid.create": "axis axes datum reference",
    "grid.repeat": "spacing spacings array bays",
    "sheet.placeView": "viewport layout drawing drawings",
    "selection.property": "edit attribute change",
    "type.create": "define template",
    "type.duplicate": "copy clone",
    "type.field": "parameter modify",
    "type.apply": "assign replace",
    "type.delete": "remove discard",
    "linear.type": "member structural assign",
    "linear.profile": "section shape cross",
    "selection.set": "pick highlight choose",
    "view.fit": "extents frame all",
    "view.open": "show activate navigate",
    "view.zoom": "magnify scale",
    "ribbon.tab": "toolbar switch",
    "ribbon.buttons": "actions menu controls",
    "tool.options": "settings setting preferences",
    "view.cursor": "crosshair position",
    "app.screenshot": "snapshot picture image",
}


def search_terms(text):
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    for word in re.findall("[a-z0-9]+", text.lower()):
        if word in {"a", "an", "the", "of", "by", "or", "and", "in", "on", "how", "to", "for", "with", "i"}:
            continue
        for ending, replacement in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
            if word.endswith(ending) and len(word) >= len(ending) + 3:
                word = word[:-len(ending)] + replacement
                break
        yield word.rstrip("e") if len(word) > 3 else word


def ranked_commands(search):
    """BM25 with extra weight for identifiers and trade keywords."""
    exact = search.strip().lower()
    if exact in COMMAND_ALIASES:
        return [COMMAND_ALIASES[exact]]
    for key in COMMANDS:
        if exact == key.lower():
            return [key]
    if "." in exact and any(exact in key.lower() for key in COMMANDS):
        return [key for key in COMMANDS if exact in key.lower()]
    wanted = set(search_terms(search))
    counts = {}
    frequency = Counter()
    for name, (description, _, _) in COMMANDS.items():
        labels = list(search_terms(name + " " + KEYWORDS.get(name, "")))
        words = list(search_terms(description))
        counts[name] = Counter(labels * 3 + words), len(words)
        frequency.update(counts[name][0].keys())
    size = len(counts)
    mean = max(1, sum(length for _, length in counts.values()) / size)
    weights = {word: math.log((size + 1) / (frequency[word] + .5)) for word in sorted(wanted) if word in frequency}
    scores = {}
    for name, (hits, length) in counts.items():
        norm = 1.2 * (.4 + .6 * length / mean)
        score = sum(weight * 2.2 * hits[word] / (hits[word] + norm)
                    for word, weight in weights.items() if hits[word])
        if score:
            scores[name] = score
    return sorted(scores, key=scores.get, reverse=True)


def command_catalog(search="", *, launcher=False):
    entries = []
    for name in ranked_commands(search) if search.strip() else COMMANDS:
        description, schema, _ = COMMANDS[name]
        entry = {"id": name, "description": description,
                 "params": {**schema, "additionalProperties": False},
                 "needs_app": name in SCREEN_COMMANDS, "changes": name in EDIT_COMMANDS}
        if launcher:
            entry["needsApp"] = entry["needs_app"]
            entry["keywords"] = KEYWORDS.get(name, "").split()
        entries.append(entry)
    if launcher:
        return {"app": "bim", "name": "Open BIM Studio", "version": SERVER_INFO["version"], "commands": entries}
    return {"commands": entries}


@tool("bim_command_search", "Return command names, or search for commands with their parameters, best match first.",
      {"search": {"type": "string"}, "max": {"type": "integer", "minimum": 1, "default": 20}})
def command_search_tool(arguments):
    search = arguments.get("search", "").strip()
    limit = arguments.get("max", 20)
    if limit < 1:
        raise ValueError("max must be positive")
    if not search:
        return text_result({"names": list(COMMANDS)})
    entries = command_catalog(search)["commands"]
    result = {"commands": entries[:limit]}
    if not entries:
        result["groups"] = sorted({key.split(".")[0] for key in COMMANDS})
    if len(entries) > limit:
        result["total"] = len(entries)
    return text_result(result)


def validate_commands(commands):
    if not isinstance(commands, list) or not commands:
        raise ValueError("commands must be a non-empty array")
    for item in commands:
        if not isinstance(item, dict) or set(item) - {"command", "params"}:
            raise ValueError("each entry accepts command and optional params")
        name, params = item.get("command"), item.get("params", {})
        if isinstance(name, str):
            name = COMMAND_ALIASES.get(name, name)
        if not isinstance(name, str) or name not in COMMANDS:
            raise ValueError(f"unknown command {name!r}, see bim_command_search")
        schema = COMMANDS[name][1]
        try:
            validate_arguments(schema, params)
            if name == "schedule.query" and len(params["sql"].encode("utf-8")) > 1024:
                raise ValueError("sql accepts at most 1024 bytes")
            for key, value in params.items():
                if isinstance(value, float) and not math.isfinite(value):
                    raise ValueError(f"{key} must be finite")
                if isinstance(value, str) and any(c in value for c in "\r\n\0"):
                    raise ValueError(f"{key} must be a single line")
                if schema["properties"][key]["type"] == "array":
                    if not isinstance(value, list) or not all(type(v) is int for v in value):
                        raise ValueError(f"{key} must be an array of integers")
        except (ToolError, ValueError) as error:
            allowed = ", ".join(schema["properties"]) or "none"
            raise ValueError(f"{name}: {error}. Accepted parameters: {allowed}") from error


def run_commands(editor, commands):
    """Check all input before the first effect. Stop at a native refusal."""
    validate_commands(commands)
    if isinstance(editor, ModelSession):
        for item in commands:
            if item["command"] in SCREEN_COMMANDS:
                raise ValueError(f"{item['command']} needs a window. Use --app with an open editor.")
    results = []
    with editor.request_lock:
        token = ACTIVE_MODELLER.set(editor)
        try:
            for item in commands:
                name = COMMAND_ALIASES.get(item["command"], item["command"])
                handler = COMMANDS[name][2]
                try:
                    check_agent_choice(editor)
                    reply = handler(item.get("params", {}))
                    results.append(json.loads(reply["content"][0]["text"]))
                except (ToolError, OSError, ValueError, TypeError, OverflowError) as error:
                    return {"results": results, "error": f"{name}: {error}"}
        finally:
            ACTIVE_MODELLER.reset(token)
    return {"results": results}


@tool("bim_command_list", "List registered commands and their parameters, optionally filtered by name or description.",
      {"search": {"type": "string"}})
def command_list_tool(arguments):
    return text_result(command_catalog(arguments.get("search", "")))


@tool("bim_command_run", "Run commands in the connected editor, stopping at the first refusal.",
      {"commands": {"type": "array", "minItems": 1, "items": {
          "type": "object", "properties": {"command": {"type": "string"}, "params": {"type": "object"}},
          "required": ["command"], "additionalProperties": False}}}, ["commands"])
def command_run_tool(arguments):
    result = run_commands(current_modeller(), arguments["commands"])
    reply = text_result(result)
    if "error" in result:
        reply["isError"] = True
    return reply


# -- the protocol ----------------------------------------------------------
def handle(message: dict, modeller: Modeller | None = None) -> dict | None:
    active = modeller or MODELLER
    token = ACTIVE_MODELLER.set(active)
    try:
        with active.request_lock:
            return _handle(message)
    finally:
        ACTIVE_MODELLER.reset(token)


def _handle(message: dict) -> dict | None:
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "request must be an object"}}
    method = message.get("method")
    identifier = message.get("id")
    if identifier is None:
        return None  # a notification
    try:
        if method == "initialize":
            requested = message.get("params", {}).get("protocolVersion", PROTOCOL_VERSION)
            result = {"protocolVersion": requested,
                      "capabilities": {"tools": {"listChanged": False}, "resources": {"listChanged": False}},
                      "serverInfo": SERVER_INFO,
                      "instructions": "Drive Open BIM Studio: call `launch` (or `connect`), look with "
                                      "`screenshot`, `state` and `elements`, act with `run_sentence` (the command line's "
                                      "sentences), `press_button` + `click`, "
                                      "the create_* tools, `select` + `set_property`, `undo`."}
        elif method == "ping":
            result = {}
        elif method == "resources/list":
            result = {"resources": [
                {"uri": uri, "name": label, "mimeType": mime, "description": COMMANDS[command][0]}
                for uri, (command, label, mime) in RESOURCES.items()
            ]}
        elif method == "resources/read":
            params = message.get("params")
            if not isinstance(params, dict) or not isinstance(params.get("uri"), str):
                return {"jsonrpc": "2.0", "id": identifier,
                        "error": {"code": -32602, "message": "resource URI must be a string"}}
            uri = params["uri"]
            if uri not in RESOURCES:
                return {"jsonrpc": "2.0", "id": identifier,
                        "error": {"code": -32002, "message": "Resource not found", "data": {"uri": uri}}}
            command, _, mime = RESOURCES[uri]
            reply = run_commands(current_modeller(), [{"command": command}])
            if "error" in reply:
                return {"jsonrpc": "2.0", "id": identifier,
                        "error": {"code": -32603, "message": reply["error"]}}
            value = reply["results"][0]
            content = {"blob": value["data"]} if mime.startswith("image/") else {"text": json.dumps(value)}
            result = {"contents": [{"uri": uri, "mimeType": mime, **content}]}
        elif method == "tools/list":
            result = {"tools": [{"name": name, "description": description, "inputSchema": schema}
                                for name, (description, schema, _) in TOOLS.items()]}
        elif method == "tools/call":
            params = message.get("params", {})
            if not isinstance(params, dict):
                return {"jsonrpc": "2.0", "id": identifier,
                        "error": {"code": -32602, "message": "tool params must be an object"}}
            name = params.get("name")
            if name not in TOOLS:
                return {"jsonrpc": "2.0", "id": identifier,
                        "error": {"code": -32602, "message": f"unknown tool {name}"}}
            try:
                arguments = params.get("arguments", {})
                check_agent_choice(current_modeller(), launch=name == "launch")
                validate_arguments(TOOLS[name][1], arguments)
                result = TOOLS[name][2](arguments)
            except (ToolError, ValueError, TypeError, KeyError, OSError) as refusal:
                result = {"content": [{"type": "text", "text": str(refusal)}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": identifier,
                    "error": {"code": -32601, "message": f"unknown method {method}"}}
        return {"jsonrpc": "2.0", "id": identifier, "result": result}
    except Exception as failure:  # never let one request end the server
        return {"jsonrpc": "2.0", "id": identifier, "error": {"code": -32603, "message": str(failure)}}


def validate_arguments(schema: dict, arguments: dict) -> None:
    if not isinstance(arguments, dict):
        raise ToolError("tool arguments must be an object")
    for name in schema.get("required", []):
        if name not in arguments:
            raise ToolError(f"missing required argument: {name}")
    types = {"string": str, "integer": int, "number": (int, float), "boolean": bool}
    for name, value in arguments.items():
        if name not in schema["properties"]:
            raise ToolError(f"unknown argument: {name}")
        field = schema["properties"][name]
        expected = field.get("type")
        if expected in types and (not isinstance(value, types[expected]) or
                                  (isinstance(value, bool) and expected in ("integer", "number"))):
            raise ToolError(f"{name} must be {expected}")
        if "enum" in field and value not in field["enum"]:
            raise ToolError(f"invalid {name}; choose from {field['enum']}")


def command_message(message, modeller=None):
    """Expose just the two command tools to clients of bim-cli mcp."""
    if not isinstance(message, dict) or message.get("id") is None:
        return handle(message, modeller)
    method = message.get("method")
    allowed = ("bim_command_search", "bim_command_run")
    params = message.get("params")
    if method == "tools/call" and isinstance(params, dict) and params.get("name") not in (*allowed, "bim_command_list"):
        return {"jsonrpc": "2.0", "id": message["id"],
                "error": {"code": -32602, "message": "use bim_command_search or bim_command_run"}}
    answer = handle(message, modeller)
    if answer and "result" in answer:
        if method == "tools/list":
            tools = answer["result"]["tools"]
            answer["result"]["tools"] = [t for t in tools if t["name"] in allowed]
        elif method == "initialize":
            answer["result"]["instructions"] = "Find commands with bim_command_search and use bim_command_run."
    return answer


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description="Open BIM Studio stdio MCP server")
    parser.add_argument("--api-folder", default=os.environ.get("OPEN_BIM_STUDIO_API_FOLDER"),
                        help="attach model tools to this API folder (or OPEN_BIM_STUDIO_API_FOLDER)")
    parser.add_argument("--pid", type=int, default=None, help="bind Windows UI to this app process")
    return parser.parse_args(argv)


def main(argv=None, *, commands_only=False, session=None) -> None:
    config = parse_arguments(argv)
    if config.api_folder:
        MODELLER.folder = Path(config.api_folder).expanduser().resolve()
    MODELLER.pid = config.pid
    # JSON-RPC and model API text use the same encoding on every platform.
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                answer = {"jsonrpc": "2.0", "id": None,
                          "error": {"code": -32700, "message": "invalid JSON"}}
            else:
                answer = command_message(message, session) if commands_only else handle(message)
            if answer is not None:
                sys.stdout.write(json.dumps(answer) + "\n")
                sys.stdout.flush()
    finally:
        (session or MODELLER).close()


if __name__ == "__main__":
    main()
