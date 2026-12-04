from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from isolate_unit_symbols import foreign_code_symbols


class UnitSymbolsTest(unittest.TestCase):
    def test_only_foreign_strong_code_is_localized(self):
        symbols = """the_obsmodel_entry T 0 8
shared_callback T 8 8
shared_const V 0 5
coff_const R 0 5
shared_weak W 0 5
"""
        self.assertEqual(foreign_code_symbols(symbols, "obsmodel"), ["shared_callback"])
