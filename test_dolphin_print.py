# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless tests; no physical printer or system installation required."""
import os
import json
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys
import subprocess
import shutil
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
            self.assertEqual(len(dp.UI_LANGUAGES[locale]),len(dp.UI_KEYS))
            self.assertTrue(all(dp.UI_LANGUAGES[locale]))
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
            self.assertEqual(entry.count(" -- %F"), 5)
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
            for orientation in ("portrait", "landscape"):
                output = root / f"{orientation}.pdf"
                dp.render_pdf(output, images, dp.Options(orientation=orientation))
                self.assertTrue(output.read_bytes().startswith(b"%PDF"))
                self.assertGreater(output.stat().st_size, 1000)

    def test_settings_are_validated_and_private(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "settings.json"
            original = dp.Options("TestPrinter", "A5", "landscape", 4, 17, True, 3)
            dp.save_settings(original, p)
            self.assertEqual(dp.read_settings(p), original)
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("files", json.loads(p.read_text()))
            p.write_text('{"per_sheet": 8, "margin": -5, "copies": 999, "paper": "invalid"}')
            self.assertEqual(dp.read_settings(p), dp.Options())
            p.write_text("invalid json")
            self.assertEqual(dp.read_settings(p), dp.Options())

    def test_layout_and_gray_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            paths=[]
            for i,color in enumerate(("red","blue","green","orange","purple")):
                image=QImage(600,300,QImage.Format.Format_RGB32)
                image.fill(QColor(color))
                path=root/f"{i}.png"
                image.save(str(path))
                paths.append(path)
            for n,pages in ((1,5),(2,3),(4,2)):
                options=dp.Options(per_sheet=n, orientation="portrait", margin=14)
                target=root/f"{n}-up.pdf"
                dp.render_pdf(target,paths,options)
                if shutil.which("pdfinfo"):
                    info=subprocess.check_output(["pdfinfo",str(target)],text=True)
                    self.assertRegex(info,rf"Pages:\s+{pages}\b")
                preview=dp.render_preview(paths[:n],options)
                self.assertFalse(preview.isNull())
                self.assertEqual(preview.pixelColor(0,0), QColor("white"))
            opts=dp.Options(per_sheet=2, orientation="portrait", margin=14, gray=True)
            preview=dp.render_preview(paths[:2],opts)
            # Sample the center of each independently placed image cell.
            for x,y,w,h in dp.page_cells(opts,"portrait"):
                c=preview.pixelColor(round((x+w/2)*preview.width()/210),
                                     round((y+h/2)*preview.height()/297))
                self.assertEqual(c.red(),c.green())
                self.assertEqual(c.green(),c.blue())
                self.assertLess(c.red(),245)
            graypdf=root/"gray.pdf"
            dp.save_pdf(graypdf,paths[:2],opts)
            if shutil.which("pdftoppm"):
                raster=root/"gray-raster"
                subprocess.run(["pdftoppm","-r","72","-singlefile","-png",str(graypdf),str(raster)],check=True,capture_output=True)
                rendered=QImage(str(raster)+".png")
                for x,y,w,h in dp.page_cells(opts,"portrait"):
                    c=rendered.pixelColor(round((x+w/2)*rendered.width()/210),
                                          round((y+h/2)*rendered.height()/297))
                    self.assertLess(max(c.red(),c.green(),c.blue())-min(c.red(),c.green(),c.blue()),3)
                    self.assertLess(c.red(),245)

    def test_direct_grayscale_and_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            path=root/"red.png"
            image=QImage(100,50,QImage.Format.Format_RGB32)
            image.fill(QColor("red"))
            image.save(str(path))
            commands=[]
            def fake(command,**kwargs):
                commands.append(command)
                self.assertTrue(Path(command[-1]).exists())
                return subprocess.CompletedProcess(command,0,"request id 44","")
            with patch.object(dp.subprocess,"run",side_effect=fake):
                dp.submit_layout("Queue",[path],dp.Options(gray=True,copies=3))
            self.assertEqual(len(commands),1)
            self.assertIn("print-color-mode=monochrome",commands[0])
            self.assertEqual(commands[0][commands[0].index("-n")+1],"3")

    def test_consecutive_direct_jobs_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = [root / "previous.png", root / "new image.png"]
            for path, color in zip(paths, ("red", "blue")):
                image = QImage(400, 200, QImage.Format.Format_RGB32)
                image.fill(QColor(color))
                self.assertTrue(image.save(str(path)))
            jobs = []
            def fake_lp(command, **kwargs):
                pdf = Path(command[-1])
                self.assertTrue(pdf.is_file())
                # Preserve the exact submitted bytes for a visual-content
                # assertion, without sending anything to a printer.
                jobs.append((command, pdf.read_bytes()))
                return subprocess.CompletedProcess(command, 0, "request id is test-1", "")
            with patch.object(dp, "default_printer_name", return_value="TestPrinter"), patch.object(dp.subprocess, "run", side_effect=fake_lp):
                dp.print_images("landscape", [paths[0]], "en")
                dp.print_images("landscape", [paths[1]], "en")
            self.assertEqual(len(jobs), 2)
            for (command, pdf), path in zip(jobs, paths):
                self.assertEqual(command[0], "lp")
                self.assertNotIn("-i", command)
                self.assertIn(path.name, command[command.index("-t") + 1])
                self.assertTrue(pdf.startswith(b"%PDF-"))
                self.assertFalse(Path(command[-1]).exists())
            self.assertNotEqual(jobs[0][0][-1], jobs[1][0][-1])
            self.assertNotEqual(jobs[0][1], jobs[1][1])
            self.assertNotEqual(dp.job_title(paths), dp.job_title(paths))
            # If Poppler is installed, rasterize both exact submitted PDFs.
            # Comparing the PDF byte strings alone would also detect changed
            # metadata and is therefore insufficient to prove distinct images.
            if shutil.which("pdftoppm"):
                for index, (_, pdf_bytes) in enumerate(jobs):
                    pdf_path = root / f"submitted-{index}.pdf"
                    pdf_path.write_bytes(pdf_bytes)
                    output = root / f"raster-{index}"
                    subprocess.run(["pdftoppm", "-r", "36", "-f", "1", "-l", "1",
                                    "-singlefile", "-png", str(pdf_path), str(output)],
                                   check=True, capture_output=True)
                    raster = QImage(str(output) + ".png")
                    self.assertFalse(raster.isNull())
                    pixel = raster.pixelColor(raster.width() // 2, raster.height() // 2)
                    if index == 0:
                        self.assertGreater(pixel.red(), 200)
                        self.assertLess(pixel.blue(), 50)
                    else:
                        self.assertGreater(pixel.blue(), 200)
                        self.assertLess(pixel.red(), 50)

    def test_corrupt_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.png"
            path.write_bytes(b"not an image")
            with self.assertRaises(dp.PrintError) as err:
                dp.read_image(path)
            self.assertEqual(err.exception.key, "read_error")


if __name__ == "__main__":
    unittest.main()
