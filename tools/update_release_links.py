# SPDX-License-Identifier: MPL-2.0
"""Refresh both READMEs from the paginated GitHub releases JSON on stdin."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

REPO = "https://github.com/majd652/open-bim-studio/releases"
PACKAGES = {
    "Windows x64 (.zip)": "Open-BIM-Studio-Windows-x64.zip",
    "Linux x64 (.tar.gz)": "Open-BIM-Studio-Linux-x64.tar.gz",
    "macOS Intel (.tar.gz)": "Open-BIM-Studio-macOS-Intel.tar.gz",
}


def links(releases):
    published = [r for r in releases if not r["draft"] and r["published_at"]]
    latest = {}
    for release in sorted(published, key=lambda r: (r["published_at"], r["id"]), reverse=True):
        files = {a["name"] for a in release["assets"] if a["state"] == "uploaded" and a["size"] > 0}
        base = REPO + "/download/" + quote(release["tag_name"], safe="") + "/"
        for label, name in PACKAGES.items():
            if name in files and label not in latest:
                latest[label] = (base + name, base + "SHA256SUMS.txt" if "SHA256SUMS.txt" in files else None)
    if latest.keys() != PACKAGES.keys():
        raise ValueError("Incomplete release history. Refusing to remove platform links.")
    packages = " · ".join(f"[{label}]({latest[label][0]})" for label in PACKAGES)
    checks = [f"[SHA256 {label.split()[0]}]({latest[label][1]})"
              for label in PACKAGES if latest[label][1]]
    return packages, " · ".join(checks + [f"[Releases]({REPO})"])


def render(text, packages, checks):
    for marker, line, expected in (("downloads", packages, 2), ("checksums", checks, 1)):
        pattern = rf"<!-- {marker} -->\n.*?\n<!-- /{marker} -->"
        block = f"<!-- {marker} -->\n{line}\n<!-- /{marker} -->"
        text, count = re.subn(pattern, block, text)
        if count != expected:
            raise ValueError(f"Expected {expected} {marker} blocks, found {count}")
    return text


if __name__ == "__main__":
    values = links(r for page in json.load(sys.stdin) for r in page)
    paths = [Path("README.md"), Path("README.nl.md")]
    updates = {p: render(p.read_text(encoding="utf-8"), *values) for p in paths}
    for path, content in updates.items():
        if path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
