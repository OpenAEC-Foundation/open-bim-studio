"""import_closure.py measures a program's import closure and the calls
between parts. A small tree in a temporary directory: two parts, an import
chain, one public and one local pattern."""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import import_closure  # noqa: E402

FILES = {
    "alpha/one.dl": "import alpha/two.dl\nfunction the alpha width of {a string:name}:\n    execute:\n        return 1\n",
    "alpha/two.dl": "# a comment\n\nlocal function the alpha secret of {integer:x}:\n    execute:\n        return x\n",
    "beta/main.dl": "import alpha/one.dl\nset w to the alpha width of (the string form of \"x\")\nset s to the alpha secret of 3\n",
}


class ImportClosureTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.directory.name)
        for name, text in FILES.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        self.tree = import_closure.Tree(root)
        self.root = root

    def tearDown(self):
        self.directory.cleanup()

    def test_closure_follows_imports_and_counts_lines(self):
        files = self.tree.closure([self.root / "beta/main.dl"])
        self.assertEqual({self.tree.name(f) for f in files}, set(FILES))
        lines, code = import_closure.by_part(self.tree, files)
        self.assertEqual(lines["alpha"], 9)
        self.assertEqual(code["alpha"], 7)

    def test_calls_count_public_patterns_across_parts_only(self):
        files = sorted(self.tree.closure([self.root / "beta/main.dl"]))
        found = [(d, p, c) for d, p, c, _, _ in import_closure.calls(self.tree, files)]
        self.assertEqual(found, [("alpha", "the alpha width of {a string:name}", "beta")])

    def test_closure_without_a_cut_leaves_its_files_out(self):
        cut = {(self.root / "alpha/one.dl").resolve()}
        files = import_closure.closure_without(self.tree, [self.root / "beta/main.dl"], cut)
        self.assertEqual({self.tree.name(f) for f in files}, {"beta/main.dl"})

    def test_literal_words_skip_parameters_and_optional_articles(self):
        self.assertEqual(import_closure.literal_words("[a|] bim wall {x} of [the] {y}"),
                         ["bim", "wall", None, "of", "the", None])


if __name__ == "__main__":
    unittest.main()
