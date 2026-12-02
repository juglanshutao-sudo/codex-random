import codecs
import json
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from star_ledger import Document


class LedgerTests(unittest.TestCase):
    def test_loop_rows_and_source_spans(self):
        data = (ROOT / "samples/survey.cif").read_bytes()
        doc = Document(data).parse()
        self.assertEqual(doc.diagnostics, [])
        loop = doc.blocks[0]["items"][1]
        self.assertEqual([row[0]["value"] for row in loop["rows"]], ["C1", "O2", "loop_"])
        multi = loop["rows"][1][1]
        self.assertEqual(multi["start"], [7, 1])
        self.assertEqual(multi["end"], [9, 2])
        self.assertEqual(data[slice(*multi["bytes"])], b";two lines including # text\n  keep this indent\n;")
        self.assertEqual(multi["value"], "two lines including # text\n  keep this indent")
        self.assertEqual([cell["missing"] for cell in loop["rows"][2]], [None, None, "inapplicable"])
        self.assertEqual(loop["rows"][1][-1]["missing"], "unknown")

    def test_partial_row_preserves_next_item(self):
        doc = Document((ROOT / "samples/damaged.cif").read_bytes()).parse()
        self.assertEqual([issue["code"] for issue in doc.diagnostics], ["incomplete-row", "duplicate-tag"])
        self.assertEqual(doc.blocks[0]["items"][1]["cell"]["value"], "complete")
        self.assertEqual(len(doc.blocks[0]["items"][0]["partial_row"]), 2)

    def test_errors(self):
        for bad, code in [(b"_x", "missing-value"), (b"loop_\n_tag", "empty-loop"),
                          (b'loop_ "value"', "loop-no-columns"), (b"_x 'never", "unterminated-quote"),
                          (b"_x\n;never", "unterminated-text"), (b"_x [abc", "reserved-prefix"),
                          (b"stop_", "unexpected-token"), (b"_x \xff", "character"),
                          (b"data_TEST", "duplicate-block"), (b"save_x", "unclosed-frame"),
                          (b"_x\n;ok\n;bad", "text-separator")]:
            with self.subTest(code=code):
                doc = Document(b"data_test\n" + bad).parse()
                self.assertIn(code, [d["code"] for d in doc.diagnostics])

    def test_semicolon_comments_apostrophes_and_crlf(self):
        data = b"data_A\r_x A#B # comment\r\n_y 'dog's ear'\r\n_z\r\n;\r\n text\r\n; _w 0"
        doc = Document(data).parse()
        self.assertEqual(doc.diagnostics, [])
        cells = [i["cell"] for i in doc.blocks[0]["items"]]
        self.assertEqual([c["value"] for c in cells], ["A#B", "dog's ear", "\n text", "0"])
        self.assertEqual(cells[2]["end"], [7, 2])
        self.assertEqual(data[slice(*cells[2]["bytes"])], b";\r\n text\r\n;")

    def test_cif2_and_empty(self):
        self.assertEqual(Document(b"#\\#CIF_2.0\ndata_new").parse().diagnostics[0]["code"], "unsupported-version")
        self.assertEqual(Document(b"# only comment").parse().diagnostics, [])

    def test_cli_cif2_marker_boundary_and_bom(self):
        marker = b"#\\#CIF_2.0"
        for prefix, code in [(marker + b"draft", 0), (codecs.BOM_UTF8 + marker, 1), (marker, 1)]:
            with self.subTest(prefix=prefix), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "input.cif"
                path.write_bytes(prefix + b"\ndata_one\n_x 7")
                p = subprocess.run([sys.executable, ROOT / "star_ledger.py", path, "--json"],
                                   capture_output=True, text=True)
                data = json.loads(p.stdout)
                self.assertEqual(p.returncode, code)
                if code:
                    self.assertEqual([d["code"] for d in data["diagnostics"]], ["unsupported-version"])
                    self.assertEqual(data["blocks"], [])
                else:
                    self.assertEqual(data["blocks"][0]["items"][0]["cell"]["value"], "7")

    def test_cli_real_damaged_and_unreadable(self):
        for name, expected in [("NA.cif", 0), ("damaged.cif", 1), ("absent.cif", 2)]:
            result = subprocess.run([sys.executable, ROOT / "star_ledger.py", ROOT / "samples" / name, "--json"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, expected)
            if expected < 2:
                report = json.loads(result.stdout)
                self.assertEqual(report["valid"], expected == 0)
                if name == "NA.cif":
                    loops = [i for i in report["blocks"][0]["items"] if i["kind"] == "loop"]
                    self.assertEqual([len(loop["rows"]) for loop in loops], [7, 2, 2])


if __name__ == "__main__":
    unittest.main()
