# SPDX-License-Identifier: MPL-2.0
"""Architecture checks supplement the real editor round trips in exchange/ifcx/tests."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]


def source(path):
    return (ROOT / path).read_text(encoding="utf-8")


class ReaderBoundaryTests(unittest.TestCase):
    def test_candidate_uses_records(self):
        reader = source("exchange/ifcx/bim_file.dl")
        self.assertIn("to get the bim candidate from ", reader)
        builder = reader.split("to get the bim candidate from ", 1)[1]
        self.assertIn("the bim reference fault of modelValue", builder)
        self.assertNotIn('content split at', builder)
        self.assertNotIn('line split at', builder)

    def test_ifcx_supplies_records_without_native_text(self):
        reader = source("exchange/ifcx/bim_ifcx_read.dl")
        self.assertIn("to get the bim file result of ifcx ", reader)
        direct = reader.split("to get the bim file result of ifcx ", 1)[1].split("\n\n#", 1)[0]
        self.assertIn("the bim candidate from ", direct)
        for legacy in ("the bim model parsed from", "the bim native text of ifcx", "BIM-SLICE"):
            self.assertNotIn(legacy, direct)

    def test_all_project_readers_use_the_direct_route(self):
        for path in ("ui/editor/bim_editor.dl", "materials/bim_library.dl",
                     "ui/shell/bim_ifc_command.dl"):
            with self.subTest(path=path):
                reader = source(path)
                self.assertIn("the bim file result of ifcx ", reader)
                self.assertNotIn("the bim native text of ifcx ", reader)

    def test_writer_and_reader_record_sets_match(self):
        writer = source("exchange/ifcx/bim_ifcx.dl")
        reader = source("exchange/ifcx/bim_ifcx_read.dl")
        written = set(re.findall(
            r'the bim openbim attribute (?:\(the string form of )?"(\w+)"', writer))
        self.assertIn("wall", written)
        self.assertIn("openaec::open-bim-studio::project", writer)
        written.add("project")
        handled = set(re.findall(r'key = "openbim::(\w+)"', reader))
        self.assertFalse(written - handled, sorted(written - handled))
        for payload in re.findall(r'\\"(\w+V1)\\"', writer):
            self.assertIn(f'record has JSON member named "{payload}"', reader)
