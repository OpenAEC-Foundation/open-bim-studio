from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dynlex_source import Declaration, declaration, executable_text
from types import SimpleNamespace
from unit_seam import definitions_of, shim_and_facade
from check_dynlex_locals import collisions


class DynLexSourceTest(unittest.TestCase):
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

    def test_short_value_survives_wrapper_generation(self):
        unit = SimpleNamespace(library="obsfiles", lists={})
        for kind in ("integer", "a string"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                source = Path(folder) / "label.dl"
                header = f"to get the label of {{{kind}:path}}:"
                source.write_text(f"{header}\n    return path\n", encoding="utf-8")
                value, = definitions_of(source)
                shim, facade = shim_and_facade(unit, value, kind, None)
                self.assertEqual(facade[0], header)
                self.assertTrue(any(line.startswith("exposed function ") for line in shim))

    def test_short_value_checks_literal_collisions(self):
        source = "to get the label of {a string:path}:\n    set label to path\n    return label\n"
        self.assertEqual(list(collisions(source)), [(2, "label")])
