"""DEB822 separators do not include arbitrary Unicode whitespace."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class FilesFieldBoundaryTest(unittest.TestCase):
    def test_unusual_path_edges_survive_first_and_continuation_lines(self):
        tool = Path(__file__).resolve().parents[1] / "dep5atlas.py"
        names = ["plan", "plan\u00a0", "\u00a0annex", "notes\u2003"]
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tree = base / "tree"
            tree.mkdir()
            for name in names:
                (tree / name).touch()
            fields = base / "copyright"
            fields.write_text(
                "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n\n"
                "Files: *\nCopyright: A\nLicense: ISC\n\n"
                "Files: plan\u00a0\n \u00a0annex\n notes\u2003\n"
                "Copyright: B\nLicense: MIT\n",
                encoding="utf-8",
            )
            raw = subprocess.check_output(
                [sys.executable, str(tool), "audit", str(tree), str(fields), "--json"],
                text=True,
            )
            owners = {r["path"]: r["winner"]["copyright"] for r in json.loads(raw)["paths"]}
        self.assertEqual(owners, {names[0]: "A", **{n: "B" for n in names[1:]}})
