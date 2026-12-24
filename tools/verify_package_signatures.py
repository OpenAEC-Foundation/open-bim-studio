# SPDX-License-Identifier: MPL-2.0
"""Verify the signatures of the supplied desktop downloads without running them."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

# Release key verified in OpenAEC-Foundation/open-bim-studio#39. A key
# rotation requires independent confirmation and a reviewed pin update.
PRIMARY = "13F6D414ADEE4ED4CD09AC60601D86C93C504D29"


def verify_status(output):
    """Read GnuPG's machine-readable signature records, never its display names."""
    signatures = []
    for line in output.splitlines():
        if not line.startswith("[GNUPG:] "):
            continue
        fields = line.split()[1:]
        if not fields:
            continue
        if fields[0] in {"EXPKEYSIG", "REVKEYSIG", "EXPSIG", "BADSIG", "ERRSIG",
                         "KEYEXPIRED", "SIGEXPIRED", "KEYREVOKED", "FAILURE"}:
            raise ValueError(f"GnuPG reported {fields[0]}")
        if fields[0] == "VALIDSIG":
            # 00 is a signature over the exact binary bytes of the download.
            if len(fields) not in (10, 11) or fields[9] != "00":
                raise ValueError("Expected a binary OpenPGP signature")
            signatures.append(fields[10] if len(fields) == 11 else fields[1])
    if signatures != [PRIMARY]:
        raise ValueError("Expected one signature by the approved OpenAEC release key")


def gpg(home, *args):
    result = subprocess.run(
        ["gpg", "--no-options", "--homedir", ".", "--batch", "--no-autostart",
         "--no-auto-key-retrieve", "--status-fd=1", *args],
        cwd=home, capture_output=True, timeout=60, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"GnuPG rejected {args[0]} (exit {result.returncode})")
    return result.stdout


def linux(package, home):
    signature = package.with_name(package.name + ".asc")
    if not signature.is_file():
        raise ValueError(f"Missing {signature.name}")
    verify_status(gpg(home, "--verify", str(signature.resolve()), str(package.resolve())))


def verify_publisher(signature, expected):
    if signature.get("status") != "Valid" or signature.get("kind") != "Authenticode":
        raise ValueError(f"Invalid embedded Authenticode signature ({signature.get('status')})")
    if not expected.strip() or signature.get("subject") != expected:
        raise ValueError("The publisher does not match the approved certificate subject")
    if signature.get("timestamp") is not True:
        raise ValueError("Missing Authenticode timestamp")


def authenticode(path, expected):
    script = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$s = Get-AuthenticodeSignature -LiteralPath $env:OBS_SIGNATURE_FILE
[pscustomobject]@{
  status = [string]$s.Status
  kind = [string]$s.SignatureType
  subject = $s.SignerCertificate.Subject
  timestamp = ($null -ne $s.TimeStamperCertificate)
} | ConvertTo-Json -Compress
"""
    if os.name != "nt":
        raise ValueError("Authenticode verification requires Windows")
    result = subprocess.run(
        ["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
        env={**os.environ, "OBS_SIGNATURE_FILE": str(path.resolve())},
        capture_output=True, encoding="utf-8", timeout=90, check=True)
    verify_publisher(json.loads(result.stdout), expected)


def windows(package, expected):
    if package.suffix.lower() in (".exe", ".msi"):
        return authenticode(package, expected)
    if package.suffix.lower() != ".zip":
        raise ValueError("Expected an EXE, MSI or portable ZIP")
    # Read only Studio. Never use an archive member as a filesystem path.
    with ZipFile(package) as archive, tempfile.TemporaryDirectory() as folder:
        candidates = [m for m in archive.infolist()
                      if m.filename.replace("\\", "/").lower().split("/")[-1] == "open-bim-studio.exe"]
        if len(candidates) != 1 or candidates[0].filename not in {
                "bin/open-bim-studio.exe", "Open BIM Studio/bin/open-bim-studio.exe"}:
            raise ValueError("Missing or ambiguous Studio application in portable ZIP")
        app = Path(folder) / "open-bim-studio.exe"
        with archive.open(candidates[0]) as source, app.open("xb") as target:
            shutil.copyfileobj(source, target)
        authenticode(app, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    platform = parser.add_mutually_exclusive_group(required=True)
    platform.add_argument("--linux-key", type=Path, help="OpenAEC public release key")
    platform.add_argument("--windows-publisher", help="Approved full certificate subject")
    parser.add_argument("packages", nargs="+", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        if args.linux_key:
            gpg(home, "--import", str(args.linux_key.resolve()))
        for package in args.packages:
            if not package.is_file() or package.stat().st_size == 0:
                raise ValueError(f"Missing or empty file {package}")
            if args.linux_key:
                linux(package, home)
            else:
                windows(package, args.windows_publisher)
            print(f"Verified signature: {package.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, BadZipFile, subprocess.SubprocessError) as error:
        sys.exit(f"Signature verification failed: {error}")
