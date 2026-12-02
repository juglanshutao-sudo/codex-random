import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("reckon.py")


class FileWorkflow(unittest.TestCase):
    def call(self, *args, stdin=None, status=0):
        result = subprocess.run([sys.executable, "-B", str(CLI), *map(str,args)],
                                input=stdin, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout

    def test_csv_edit_cycle_explain_reopen_and_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv, book, loop, fixed = [root / n for n in ("i.csv","b.json","loop.json","fixed.json")]
            csv.write_text('"line, one",2,=B1*4\n,,=C1+10\n', encoding="utf-8")
            self.call("import-csv", csv, book)
            self.call("run", book, "-", "--save", loop, stdin='{"set":{"B1":"=C1"}}\n')
            error = json.loads(self.call("inspect", loop, "C2", "--json"))
            self.assertEqual(error["path"], ["C2","C1"])
            self.assertEqual(error["cycle"], ["B1","C1","B1"])
            trace = json.loads(self.call("run", loop, "-", "--save", fixed, "--json",
                                         stdin='{"set":{"B1":3}}\n'))
            self.assertEqual(trace["updates"]["C2"]["after"], 22)
            self.assertEqual(json.loads(self.call("inspect", fixed, "A1","--json"))["value"], "line, one")
            self.assertEqual(json.loads(self.call("inspect", fixed, "C2","--json"))["value"], 22)
            self.assertEqual(json.loads(self.call("show", fixed, "--json"))["C2"], 22)

    def test_invalid_stream_never_saves_partial_book(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book, output = root/"in.json", root/"out.json"
            book.write_text('{"format":"cell-reckoner/1","cells":{"A1":1}}')
            self.call("run", book, "-", "--save", output, status=2,
                      stdin='{"set":{"A1":2}}\n{"set":{"A1":3,"a1":4}}\n')
            self.assertFalse(output.exists())
            self.call("run", book, "-", "--save", output, status=2,
                      stdin='{"set":{"A1":2,"A1":3}}\n')
            self.assertFalse(output.exists())

    def test_output_collision_preserves_first_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv, output = root/"i.csv", root/"b.json"
            csv.write_text("1,2\n")
            output.write_text("prior output")
            self.call("import-csv", csv, output, status=2)
            self.assertEqual(output.read_text(), "prior output")
