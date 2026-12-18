# SPDX-License-Identifier: MPL-2.0
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("pwsh"), "requires PowerShell 7")
class StudioLauncher(unittest.TestCase):
    def test_missing_shader_keeps_previous_executable(self):
        with tempfile.TemporaryDirectory(prefix="Studio test ", dir=Path.cwd()) as temp:
            root = Path(temp)
            script = Path("scripts/publish-desktop.ps1")
            (root / "scripts").mkdir()
            shutil.copy(Path(__file__).resolve().parents[2] / script, root / script)
            previous = root / "build/windows-app/open-bim-studio.exe"
            previous.parent.mkdir(parents=True)
            previous.write_bytes(b"previous")
            for name in ("bin/open-bim-studio.exe", "fonts/osifont.ttf"):
                item = root / "package" / name
                item.parent.mkdir(parents=True)
                item.touch()
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-File", str(root / script), "-Package", str(root / "package")],
                text=True, capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("screen_vertex.spv", result.stderr)
            self.assertEqual(previous.read_bytes(), b"previous")

    def test_build_and_start(self):
        with tempfile.TemporaryDirectory(prefix="Studio test ", dir=Path.cwd()) as temp:
            root = Path(temp)
            shutil.copy(Path(__file__).resolve().parents[2] / "studio.ps1", root)
            (root / "scripts").mkdir()
            builder = root / "scripts/build-desktop.ps1"
            builder.write_text("exit 1")
            exe = root / "build/windows-app/open-bim-studio.exe"
            exe.parent.mkdir(parents=True)
            exe.touch()

            def run(args):
                return subprocess.run(
                    ["pwsh", "-NoProfile", "-WorkingDirectory", str(root), "-Command",
                     "function Start-Process($FilePath,$WorkingDirectory,$ArgumentList) { "
                     "Write-Output $FilePath,$WorkingDirectory,$ArgumentList }; "
                     "& ./studio.ps1 " + args],
                    cwd=root, text=True, capture_output=True, timeout=30)

            failed = run("build")
            self.assertNotEqual(failed.returncode, 0)
            self.assertNotIn(str(exe), failed.stdout)
            builder.write_text("exit 0")
            built = run("build -NoStart")
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertNotIn(str(exe), built.stdout)
            for args in ("build -Example", "-Example"):
                result = run(args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(),
                                 [str(exe), str(exe.parent), "--example"])
            exe.unlink()
            self.assertNotEqual(run("").returncode, 0)
