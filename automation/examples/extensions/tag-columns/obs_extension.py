# SPDX-License-Identifier: MPL-2.0
"""Client of the Open BIM Studio automation API for extensions.

One file, standard library only: copy it beside your extension's script.
The application starts an extension's program with the folder to talk to in
OPEN_BIM_STUDIO_API_FOLDER; `App()` reads it. Outside the application, start
the editor with `--api FOLDER` and set that variable (or pass the folder) to
develop a script against it.

    from obs_extension import App

    app = App()
    columns = [m for m in app.elements()["linears"] if m["role"] == 0]
    with app.group("Tag columns"):          # one undo step, rolled back on an error
        for column in columns:
            app.tag(column["id"], column["start"][0] + 0.4, column["start"][1] + 0.4)
    app.message(f"Tagged {len(columns)} columns")

The protocol (docs/wiki/Automation-API.md): a request is lines (an id, a
verb, its arguments), written as `request.tmp` and renamed to `request`; the
answer is `response`: the id, then a JSON object with "ok".
"""
import contextlib
import json
import os
import time

API_VERSION = 1


class ApiError(RuntimeError):
    """The application refused a request, or did not answer in time."""


class App:
    def __init__(self, folder=None, timeout=10.0):
        folder = folder or os.environ.get("OPEN_BIM_STUDIO_API_FOLDER")
        if not folder:
            raise ApiError("no API folder: set OPEN_BIM_STUDIO_API_FOLDER or pass folder=")
        self.folder = folder
        self.timeout = timeout
        self._next_id = 0
        offered = os.environ.get("OPEN_BIM_STUDIO_API_VERSION")
        if offered and offered != str(API_VERSION):
            raise ApiError(f"this client speaks API version {API_VERSION}, the application offers {offered}")

    def request(self, verb, *arguments):
        """Sends one request and returns the answer's JSON object; raises ApiError when refused."""
        lines = [str(argument) for argument in arguments]
        if any("\n" in line or "\r" in line for line in lines):
            raise ApiError("an argument cannot hold a line break")
        self._next_id += 1
        request_id = f"{os.getpid()}-{self._next_id}"
        request_path = os.path.join(self.folder, "request")
        response_path = os.path.join(self.folder, "response")
        with contextlib.suppress(FileNotFoundError):
            os.remove(response_path)
        with open(request_path + ".tmp", "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join([request_id, verb, *lines]) + "\n")
        os.replace(request_path + ".tmp", request_path)
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                with open(response_path, encoding="utf-8") as handle:
                    answered_id, _, body = handle.read().partition("\n")
            except FileNotFoundError:
                answered_id = None
            if answered_id == request_id:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(response_path)
                answer = json.loads(body)
                if not answer.get("ok"):
                    raise ApiError(f"{verb}: {answer.get('error', 'refused')}")
                return answer
            if time.monotonic() > deadline:
                raise ApiError(f"{verb}: no answer within {self.timeout} s")
            time.sleep(0.005)

    # Reading.
    def state(self):
        return self.request("state")

    def elements(self):
        return self.request("elements")

    def tags(self):
        return self.request("tags")["tags"]

    # Changing.
    def tag(self, element_id, x, y):
        """Tags element `element_id`, the tag placed at x, y (metres); returns the tag's id."""
        return self.request("tag", element_id, x, y)["id"]

    def select(self, *element_ids):
        return self.request("select", *element_ids)

    def set_property(self, code, text):
        return self.request("property", code, text)

    def run(self, sentence):
        """One sentence of the command line, such as 'draw a wall from (0, 0) to (5, 0)'."""
        return self.request("run", sentence)

    def message(self, text):
        """Puts `text` on the status line."""
        return self.request("message", text)

    @contextlib.contextmanager
    def group(self, name=""):
        """Everything changed inside is one undo step; taken back when an error leaves the block."""
        self.request("begin", name)
        try:
            yield self
        except BaseException:
            with contextlib.suppress(ApiError):
                self.request("rollback")
            raise
        self.request("commit")
