"""Regression checks for the isolated DynLex release build."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portable_build as build


class PortableBuildTest(unittest.TestCase):
    def test_preview_includes_language_catalogues(self):
        with tempfile.TemporaryDirectory() as output:
            build.copy_catalogues(Path(output))
            for locale in ('en', 'nl', 'lo'):
                path = Path('localisation/messages') / f'{locale}.json'
                self.assertEqual((Path(output) / path).read_bytes(), (build.ROOT / path).read_bytes())

    def test_test_programs_import_existing_unit_files(self):
        for source in build.ROOT.glob('*/*/tests/*.dl'):
            if source.parts[-4] in ('build', 'tools'):
                continue
            for line in source.read_text(encoding='utf-8-sig').splitlines():
                if line.startswith('import units/'):
                    target = line.split()[1]
                    self.assertTrue((build.ROOT / target).is_file(), f'{source}: {target}')

    def test_imports_only(self):
        source = 'import ui\\shell\\screen.dl\nprint "a\\b"\n'
        self.assertEqual(build.normalize(source), 'import ui/shell/screen.dl\nprint "a\\b"\n')

    def test_migrated_syntax_is_preserved(self):
        source = 'if not (x mod 2 = 0):\n    print line "odd"\n'
        self.assertEqual(build.normalize(source), source)

    def test_stage_legacy_patterns_without_editing_strings(self):
        source = ('if the inverse of (the remainder of i divided by n = 0):\n'
                  '    print "the inverse of x" as a line\n'
                  'set centre to sum cad divided by count # the inverse of x\n')
        expected = ('if not (i mod n = 0):\n'
                    '    print line "the inverse of x"\n'
                    'set centre to sum cad divided by count # the inverse of x\n')
        self.assertEqual(build.normalize(source), expected)
        self.assertEqual(build.normalize(expected), expected)

    def test_windows_desktop_has_no_console_and_test_executables_keep_theirs(self):
        compiler = ["cc", "-std=c11", "platform/obs_platform.c"]
        desktop = build.desktop_link(compiler, "win32")
        self.assertIn("-mwindows", desktop)
        self.assertNotIn("-mwindows", compiler)
        for platform in ("linux", "darwin"):
            self.assertEqual(build.desktop_link(compiler, platform), compiler)

    def test_packaging_refuses_a_console_or_truncated_windows_executable(self):
        with tempfile.TemporaryDirectory() as output:
            program = Path(output) / "open-bim-studio.exe"
            header = bytearray(256)
            header[:2] = b"MZ"
            header[60:64] = (128).to_bytes(4, "little")
            header[128:132] = b"PE\0\0"
            header[152:154] = b"\x0b\x02"
            header[220] = 2
            program.write_bytes(header)
            build.check_windows_desktop(program)
            header[220] = 3
            for data in (header, header[:204], b""):
                program.write_bytes(data)
                with self.assertRaisesRegex(RuntimeError, "Windows GUI"):
                    build.check_windows_desktop(program)

    def test_target_specific_linking(self):
        self.assertIn('-lX11', build.libraries('linux'))
        self.assertNotIn('-lX11', build.libraries('darwin'))
        self.assertIn('-lvulkan-1', build.libraries('win32'))
        self.assertIn('-lpng', build.libraries('darwin'))

    def test_nested_font_padding(self):
        source = 'the remainder of (4 - (the remainder of size divided by 4)) divided by 4'
        self.assertEqual(build.normalize(source), '(4 - (size mod 4)) mod 4')
