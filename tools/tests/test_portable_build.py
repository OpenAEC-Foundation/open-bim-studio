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

    def test_target_specific_linking(self):
        self.assertIn('-lX11', build.libraries('linux'))
        self.assertNotIn('-lX11', build.libraries('darwin'))
        self.assertIn('-lvulkan-1', build.libraries('win32'))
        self.assertIn('-lpng', build.libraries('darwin'))

    def test_nested_font_padding(self):
        source = 'the remainder of (4 - (the remainder of size divided by 4)) divided by 4'
        self.assertEqual(build.normalize(source), '(4 - (size mod 4)) mod 4')
