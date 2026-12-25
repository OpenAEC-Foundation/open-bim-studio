# SPDX-License-Identifier: MPL-2.0
"""Drawing import routes and PDF options, with no external converter required."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "exchange/import/drawing_to_lines.py"
spec = importlib.util.spec_from_file_location("drawing_to_lines", SOURCE)
drawing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drawing)


class DrawingFormats(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_header_wins_over_the_extension(self):
        for name, head, fmt in (
            ("sheet.dwg", b"%PDF-1.6\n", ".pdf"),
            ("sheet.pdf", b"AC1032\x00\x00", ".dwg"),
            ("sheet.DWG", b"  0\r\nSECTION\r\n  2\r\nENTITIES\r\n", ".dxf"),
            ("drawing", b"0\nSECTION\n", ".dxf"),
            ("sheet.DxF", b"999\ncomment\n", ".dxf"),
        ):
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(head)
                self.assertEqual(drawing.drawing_format(path), fmt)

    def test_second_sheet_and_scale(self):
        path = self.root / "detail book.dwg"
        path.write_bytes(b"%PDF-1.6\n")
        def convert(command, **_):
            self.assertEqual(command[1:6], ["-svg", "-f", "2", "-l", "2"])
            self.assertEqual(command[-2], str(path))
            Path(command[-1]).write_text(
                '<svg viewBox="0 0 72 72"><path d="M 0 72 L 72 72"/></svg>',
                encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)
        out = io.StringIO()
        with patch.object(sys, "argv", ["drawing_to_lines", str(path), "--page", "2", "--scale", "50"]), \
                patch.object(drawing.shutil, "which", return_value="pdftocairo"), \
                patch.object(drawing.subprocess, "run", side_effect=convert), \
                contextlib.redirect_stdout(out):
            drawing.main()
        rows = out.getvalue().splitlines()
        self.assertEqual(rows[0], "bimlines 1")
        self.assertEqual(list(map(float, rows[1].split()[1:])), [0, 0, 1.27, 0])

    def test_invalid_page_and_scale_are_rejected_before_conversion(self):
        path = self.root / "sheet.pdf"
        path.write_bytes(b"%PDF-1.7\n")
        for option, value in (("--page", "0"), ("--page", "-3"), ("--scale", "0"),
                              ("--scale", "-1"), ("--scale", "nan"), ("--scale", "inf")):
            with self.subTest(option=option, value=value), \
                    patch.object(sys, "argv", ["drawing_to_lines", str(path), option, value]), \
                    patch.object(drawing, "read_pdf", return_value=[]) as convert, \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    drawing.main()
                convert.assert_not_called()

    def test_failed_conversion_cannot_publish_partial_lines(self):
        def partial(command, **_):
            Path(command[-1]).write_text("<svg/>", encoding="utf-8")
            return subprocess.CompletedProcess(command, 1)
        with patch.object(drawing.shutil, "which", return_value="pdftocairo"), \
                patch.object(drawing.subprocess, "run", side_effect=partial), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            drawing.read_pdf(self.root / "sheet.pdf", 100.0)
