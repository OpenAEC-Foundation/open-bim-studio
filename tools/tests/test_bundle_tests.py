# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bundle_tests


class BundleTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.tests = self.root / "sample" / "tests"
        self.tests.mkdir(parents=True)

    def test_helpers_stay_outside_runners(self):
        source = """import lib/std.dl
answer means: 42
to get value of {integer:n}:
    return n
to report: print line answer
exposed function sample {integer:input}:
    execute:
        return input
print line (value of answer)
report
"""
        for name in ("alpha", "beta"):
            (self.tests / f"{name}.dl").write_text(source, encoding="utf-8")
            (self.tests / f"{name}.expected.txt").write_text("42\n42\n", encoding="utf-8")
        bundle_tests.make(self.root, "checks", ["alpha", "beta"])
        program = (self.root / "checks.dl").read_text(encoding="utf-8")
        for header in ("answer means:", "to get value", "to report:", "exposed function"):
            self.assertEqual(program.count("\n" + header), 1)
        self.assertEqual(program.count("\n    print line (value of answer)"), 2)
        self.assertEqual(program.count("\nto run bim bundled test "), 2)
        self.assertEqual((self.root / "checks.expected.txt").read_text(encoding="utf-8"),
                         "=== alpha\n42\n42\n=== beta\n42\n42\n")

    def test_conflicting_inline_bodies_are_reported(self):
        for name in ("one", "two"):
            (self.tests / f"{name}.dl").write_text(f'to report: print line "{name}"\n')
        with self.assertRaisesRegex(SystemExit, "differs"):
            bundle_tests.make(self.root, "checks", ["one", "two"])
