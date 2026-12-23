# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless tests; no physical printer or system installation required."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dolphin_print as dp
from PyQt6.QtGui import QImage, QColor, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import QApplication

APP = QApplication.instance() or QApplication([])


class PrintTests(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(dp.fit_rect(200, 100, 100, 100), (0, 25, 100, 50))
        self.assertEqual(dp.fit_rect(100, 200, 100, 100), (25, 0, 50, 100))
        with self.assertRaises(dp.PrintError):
            dp.fit_rect(0, 200, 100, 100)

    def test_locales(self):
        for locale, messages in dp.LANGUAGES.items():
            self.assertEqual(len(messages), len(dp.KEYS))
            self.assertTrue(all(messages))
            if locale != "en":
                self.assertIn(f"X-KDE-Submenu[{locale}]", dp.desktop_text("/test.py"))
        with patch.dict(os.environ, {"LANGUAGE": "de_DE:en"}):
            self.assertEqual(dp.language(), "de")

    def test_install_uninstall(self):
        with tempfile.TemporaryDirectory(prefix="Dolphin Print ") as directory:
            desktop = dp.install(directory)
            script, expected = dp.install_paths(directory)
            self.assertEqual(desktop, expected)
            self.assertTrue(os.access(script, os.X_OK))
            self.assertTrue(os.access(desktop, os.X_OK))
            entry = desktop.read_text()
            self.assertIn("X-KDE-Submenu[de]=Ausdrucken", entry)
            self.assertEqual(entry.count(" -- %F"), 4)
            self.assertIn(str(script), entry)
            unrelated = script.parent / "keep.txt"
            unrelated.write_text("keep")
            dp.install(directory)
            dp.uninstall(directory)
            self.assertFalse(script.exists())
            self.assertFalse(desktop.exists())
            self.assertTrue(unrelated.exists())

    def test_pdf_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            images = []
            for name, w, h in [("wide image.png", 400, 200), ("hoch ä.png", 200, 400)]:
                image = QImage(w, h, QImage.Format.Format_ARGB32)
                image.fill(QColor("#1565c0"))
                path = root / name
                self.assertTrue(image.save(str(path)))
                images.append(path)
            self.assertEqual(dp.orientation_for(dp.read_image(images[0])), QPageLayout.Orientation.Landscape)
            self.assertEqual(dp.orientation_for(dp.read_image(images[1])), QPageLayout.Orientation.Portrait)
            for orientation in (QPageLayout.Orientation.Portrait, QPageLayout.Orientation.Landscape):
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                output = root / f"{orientation.name}.pdf"
                printer.setOutputFileName(str(output))
                dp.set_a4(printer, orientation)
                dp.draw_pages(printer, images)
                self.assertTrue(output.read_bytes().startswith(b"%PDF"))
                self.assertGreater(output.stat().st_size, 1000)
                self.assertEqual(printer.pageLayout().orientation(), orientation)

    def test_corrupt_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.png"
            path.write_bytes(b"not an image")
            with self.assertRaises(dp.PrintError) as err:
                dp.read_image(path)
            self.assertEqual(err.exception.key, "read_error")


if __name__ == "__main__":
    unittest.main()
