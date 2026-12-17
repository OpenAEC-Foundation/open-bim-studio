"""Regression checks for the isolated DynLex release build."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portable_build as build


class PortableBuildTest(unittest.TestCase):
    def test_imports_only(self):
        source = 'import ui\\shell\\screen.dl\nprint "a\\b"\n'
        self.assertEqual(build.normalize(source), 'import ui/shell/screen.dl\nprint "a\\b"\n')

    def test_compatibility_is_opt_in(self):
        self.assertEqual(build.normalize('ignore 0\n'), 'ignore 0\n')
        for expression in ['the inverse of ready', 'the remainder of a divided by b', 'print x as a line']:
            self.assertTrue(build.normalize(expression).startswith('import lib/compat.dl\n'))

    def test_target_specific_linking(self):
        self.assertIn('-lX11', build.libraries('linux'))
        self.assertNotIn('-lX11', build.libraries('darwin'))
        self.assertIn('-lvulkan-1', build.libraries('win32'))
        self.assertIn('-lpng', build.libraries('darwin'))
