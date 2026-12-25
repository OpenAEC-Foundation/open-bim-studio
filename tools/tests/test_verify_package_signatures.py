# SPDX-License-Identifier: MPL-2.0
"""Signature policy tests use no private keys, installers or credentials."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve().parents[1] / "verify_package_signatures.py"
SPEC = importlib.util.spec_from_file_location("verify_package_signatures", SCRIPT)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


class SignatureTests(unittest.TestCase):
    def test_pinned_primary_and_its_subkey(self):
        for signing in (check.PRIMARY, 'A' * 40):
            status = f"[GNUPG:] VALIDSIG {signing} 2026-10-29 1 0 4 0 22 8 00 {check.PRIMARY}"
            check.verify_status(status)

    def test_reject_untrusted_invalid_or_ambiguous_signature(self):
        good = f"[GNUPG:] VALIDSIG {check.PRIMARY} 2026-10-29 1 0 4 0 22 8 00 {check.PRIMARY}"
        for status in ("", "noise " + good, good + "\n" + good,
                       good.replace(check.PRIMARY, "A" * 40), good.replace(" 00 ", " 01 "),
                       good.split(" 2026")[0], good + "\n[GNUPG:] EXPKEYSIG abc",
                       good + "\n[GNUPG:] REVKEYSIG abc", good + "\n[GNUPG:] BADSIG abc"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                check.verify_status(status)

    def test_missing_signature_stops_before_verification(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(check, "gpg") as invoke:
            package = Path(folder) / "studio.tar.gz"
            package.write_bytes(b"sample")
            with self.assertRaisesRegex(ValueError, "asc"):
                check.linux(package, Path(folder))
            invoke.assert_not_called()

    def test_windows_policy(self):
        signature = dict(status="Valid", subject="CN=Example", timestamp=True, kind="Authenticode")
        check.verify_publisher(signature, "CN=Example")
        for field, value in [("subject", "CN=Other"), ("subject", "CN=Example Inc"),
                             ("timestamp", False), ("status", "NotSigned"),
                             ("status", "HashMismatch"), ("kind", "Catalog")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                check.verify_publisher({**signature, field: value}, "CN=Example")

    def test_portable_only_reads_the_expected_entry(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "studio.zip"
            with ZipFile(archive, "w") as z:
                z.writestr("../open-bim-studio.exe", b"unrelated")
            with self.assertRaises(ValueError):
                check.windows(archive, "CN=Example")
            with ZipFile(archive, "w") as z:
                z.writestr("Open BIM Studio/bin/open-bim-studio.exe", b"studio")
                z.writestr("../unrelated-file", b"test")
            def verify(path, expected):
                self.assertEqual(expected, "CN=Example")
                self.assertEqual(path.read_bytes(), b"studio")
            with patch.object(check, "authenticode", side_effect=verify) as verify_file:
                check.windows(archive, "CN=Example")
                verify_file.assert_called_once()
            self.assertFalse(verify_file.call_args.args[0].exists())

    def test_ambiguous_application_in_portable_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / "studio.zip"
            with ZipFile(archive, "w") as z:
                z.writestr("bin/open-bim-studio.exe", b"one")
                z.writestr("Open BIM Studio/bin/open-bim-studio.exe", b"two")
            with self.assertRaises(ValueError):
                check.windows(archive, "CN=Example")
