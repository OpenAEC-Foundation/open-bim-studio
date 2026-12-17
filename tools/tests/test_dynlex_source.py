from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dynlex_source import Declaration, declaration, executable_text
from unit_seam import definitions_of


class DynLexSourceTest(unittest.TestCase):
    def test_type_menu_probe_uses_action_body(self):
        path = Path(__file__).resolve().parents[1] / 'probes/type_menu_probe.dl'
        check = next(d for d in definitions_of(path) if d.pattern.startswith('check type menu UI '))
        self.assertEqual(check.header.kind, 'action')
        self.assertEqual(check.lines[1], '    if condition = false:')

    def test_function_and_inline_action(self):
        self.assertEqual(declaration('local function write {C string:text}: # note'),
                         Declaration('write {C string:text}', True, 'function', ''))
        self.assertEqual(declaration('to announce: print line "# next: step" # note'),
                         Declaration('announce', False, 'action', 'print line "# next: step"'))

    def test_value_and_replacement_are_unit_definitions(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'unit.dl'
            source.write_text('to get next item {integer:x}:\n    return x + 1\nlimit means: 7\n', encoding='utf-8')
            value, constant = definitions_of(source)
        self.assertEqual(value.pattern, 'next item {integer:x}')
        self.assertFalse(value.replacement)
        self.assertEqual(constant.pattern, 'limit')
        self.assertTrue(constant.replacement)

    def test_inline_calls_stay_visible_to_unit_scans(self):
        self.assertEqual(executable_text('to run: build part'), 'build part')
        self.assertEqual(executable_text('bounds means: measured bounds'), 'measured bounds')
        self.assertEqual(executable_text('if text = "means:":'), 'if text = "means:":')
