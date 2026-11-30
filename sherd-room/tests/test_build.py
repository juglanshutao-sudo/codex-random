"""Exercise the offline build with small, identifiable assets."""

import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


BUILD = Path(__file__).resolve().parents[1] / "build.py"


class OfflineBuildTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        assets = self.root / "assets"
        assets.mkdir()
        for filename, content in {
            "deer.webp": b"a", "lotus.webp": b"b", "fish.webp": b"c",
            "display.woff2": b"d", "felt.webp": b"e",
            "FONT-LICENSE.txt": b"Copyright A & B\nLicensed for distribution.",
        }.items():
            (assets / filename).write_bytes(content)
        scripts = ["engine.js", "board.js", "plate-export.js", "game.js"]
        (self.root / "index.html").write_text(
            '<html><head><link rel="stylesheet" href="./style.css"></head><body>'
            + "".join(f'<script src="./{name}"></script>' for name in scripts)
            + "</body></html>", encoding="utf-8",
        )
        (self.root / "style.css").write_text(
            "@font-face{src:url('./assets/display.woff2')} "
            ".board{background:url('./assets/felt.webp')}", encoding="utf-8",
        )
        (self.root / "engine.js").write_text("/* physics */", encoding="utf-8")
        (self.root / "board.js").write_text("/* interactions */", encoding="utf-8")
        (self.root / "plate-export.js").write_text("/* conservation record */", encoding="utf-8")
        (self.root / "game.js").write_text(
            """const art = ['./assets/deer.webp','./assets/lotus.webp','./assets/fish.webp'];
const closingTag = "</ScRiPt>";""", encoding="utf-8",
        )

    def render(self):
        self.assertTrue(BUILD.is_file(), "The offline build script is missing")
        return runpy.run_path(str(BUILD))["bundle"](self.root)

    def test_all_media_and_code_survive_inlining(self):
        html = self.render()
        self.assertEqual(self.render(), html)
        for encoded in ("YQ==", "Yg==", "Yw==", "ZQ=="):
            self.assertIn("data:image/webp;base64," + encoded, html)
        self.assertIn("data:font/woff2;base64,ZA==", html)
        self.assertNotIn("./assets/", html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("</ScRiPt>", html)
        self.assertLess(html.index("physics"), html.index("interactions"))
        self.assertLess(html.index("interactions"), html.index("conservation record"))
        self.assertLess(html.index("conservation record"), html.index("const art"))
        self.assertIn("Licensed for distribution.", html)

    def test_missing_art_stops_build(self):
        (self.root / "assets/lotus.webp").unlink()
        with self.assertRaisesRegex(FileNotFoundError, "lotus.webp"):
            self.render()

    def test_archive_contains_only_the_reproducible_standalone(self):
        builder = shutil.copy(BUILD, self.root)
        subprocess.run([sys.executable, builder], check=True, capture_output=True)
        archive = self.root / "sherd-room.zip"
        self.assertTrue(archive.is_file(), "The downloadable ZIP is missing")
        with zipfile.ZipFile(archive) as package:
            self.assertEqual(package.namelist(), ["sherd-room.html"])
            member = package.getinfo("sherd-room.html")
            self.assertEqual(member.date_time, (1980, 1, 1, 0, 0, 0))
            self.assertEqual(package.read(member), (self.root / member.filename).read_bytes())
        first = archive.read_bytes()
        subprocess.run([sys.executable, builder], check=True, capture_output=True)
        self.assertEqual(archive.read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
