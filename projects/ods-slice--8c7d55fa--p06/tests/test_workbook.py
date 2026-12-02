import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from ods_slice import inspect, Window

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "dispatch.ods"
MIME = "application/vnd.oasis.opendocument.spreadsheet"
NS = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
      'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"')


def make_ods(path, rows):
    with ZipFile(path, "w") as archive:
        archive.writestr("mimetype", MIME)
        archive.writestr("content.xml",
            f'<office:document-content {NS}><office:body><office:spreadsheet>'
            f'<table:table table:name="Data">{rows}</table:table>'
            '</office:spreadsheet></office:body></office:document-content>', ZIP_DEFLATED)


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "ods_slice.py"), *args], text=True,
                          capture_output=True, timeout=10)


class WorkbookTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.ods"

    def test_json_lines_reconciles_with_full_report(self):
        args = ("slice", EXAMPLE, "--sheet", "Shipments", "--range", "B1:F4")
        full = cli(*args, "--format", "json")
        lines = cli(*args, "--format", "jsonl")
        self.assertEqual(lines.returncode, 0, lines.stderr)
        records = [json.loads(line) for line in lines.stdout.splitlines()]
        self.assertEqual(len(records), 20)
        self.assertEqual([r["sheet"] for r in records], ["Shipments"] * 20)
        self.assertEqual([{k: v for k, v in r.items() if k != "sheet"} for r in records],
                         json.loads(full.stdout)["cells"])

    def test_real_calc_export_and_unchanged_input(self):
        before = hashlib.sha256(EXAMPLE.read_bytes()).digest()
        sheets = cli("sheets", EXAMPLE, "--format", "json")
        self.assertEqual(json.loads(sheets.stdout)["sheets"], ["Shipments", "Dispatch notes"])
        output = cli("slice", EXAMPLE, "--sheet", "Shipments", "--range", "B3:F3", "--format", "json")
        self.assertEqual(output.returncode, 0, output.stderr)
        cells = json.loads(output.stdout)["cells"]
        self.assertEqual([(x["address"], x.get("value")) for x in cells],
                         [("B3", "3"), ("C3", "12"), ("D3", "36"), ("E3", "false"), ("F3", None)])
        self.assertEqual((cells[2]["formula"], cells[2]["cache"]), ("of:=[.B3]*[.C3]", "present"))
        self.assertEqual(cells[4]["kind"], "missing")
        fail = cli("slice", EXAMPLE, "--sheet", "typo", "--range", "A1")
        self.assertEqual(fail.returncode, 2)
        self.assertEqual(fail.stdout, "")
        self.assertIn("Available sheets", fail.stderr)
        self.assertEqual(before, hashlib.sha256(EXAMPLE.read_bytes()).digest())

    def test_large_nonempty_runs(self):
        make_ods(self.path, '<table:table-row table:number-rows-repeated="1048576">'
                 '<table:table-cell table:number-columns-repeated="16384" office:value-type="string">'
                 '<text:p>batch</text:p></table:table-cell></table:table-row>')
        result = cli("slice", self.path, "--sheet", "Data", "--range", "XFC1048575:XFD1048576", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        records = json.loads(result.stdout)["cells"]
        self.assertEqual([r["address"] for r in records], ["XFC1048575", "XFD1048575", "XFC1048576", "XFD1048576"])
        self.assertTrue(all(r["value"] == "batch" and r["run"]["start"] == "A1" for r in records))

    def test_merge_from_outside_preserves_underlying_content(self):
        rows = '''
        <table:table-row><table:table-cell table:number-columns-spanned="2" table:number-rows-spanned="2"/>
        <table:covered-table-cell/></table:table-row><table:table-row>
        <table:covered-table-cell/><table:covered-table-cell office:value-type="string">
        <text:p>pre-merge</text:p></table:covered-table-cell></table:table-row>
        '''
        make_ods(self.path, rows)
        cell, = inspect(self.path, "Data", Window.parse("B2"))["cells"]
        self.assertEqual((cell["kind"], cell["covered_by"], cell["value"]), ("covered", "A1", "pre-merge"))

    def test_grouped_rows_nested_tables_and_annotations(self):
        make_ods(self.path, '''<table:table-row-group><table:table-header-rows><table:table-row>
        <table:table-cell office:value-type="string"><text:p>Line<text:s text:c="2"/><text:span>one</text:span><text:tab/>x</text:p>
        <text:p>Next<text:line-break/>line</text:p>
        <office:annotation><text:p>private annotation</text:p></office:annotation>
        <table:table table:name="Nested"><table:table-row><table:table-cell/></table:table-row></table:table>
        </table:table-cell></table:table-row></table:table-header-rows></table:table-row-group>''')
        report = inspect(self.path, "Data", Window.parse("A1:A2"))["cells"]
        self.assertEqual(report[0]["value"], "Line  one\tx\nNext\nline")
        self.assertEqual(report[1]["kind"], "missing")
        self.assertEqual(inspect(self.path)["sheets"], ["Data"])

    def test_value_states(self):
        make_ods(self.path, '''<table:table-row><table:table-cell/>
        <table:table-cell office:value-type="string" office:string-value=""/>
        <table:table-cell table:formula="of:=1+2"/>
        <table:table-cell office:value-type="float" office:value="0.000"/>
        <table:table-cell office:value-type="boolean" office:boolean-value="false"/>
        <table:table-cell office:value-type="currency" office:value="1.250" office:currency="EUR"><text:p>€1.25</text:p></table:table-cell>
        <table:table-cell table:formula="of:=1" office:value-type="string" office:string-value=""/>
        <table:table-cell office:value-type="date" office:date-value="2026-12-01"/>
        <table:table-cell office:value-type="time" office:time-value="PT1H"/>
        <table:table-cell office:value-type="percentage" office:value="0.10"/>
        <table:table-cell office:value-type="string"><text:p>NA</text:p></table:table-cell>
        </table:table-row>''')
        cells = inspect(self.path, "Data", Window.parse("A1:L1"))["cells"]
        self.assertEqual(cells[0]["kind"], "blank")
        self.assertEqual([c.get("value") for c in cells], [None, "", None, "0.000", "false", "1.250", "",
                                                           "2026-12-01", "PT1H", "0.10", "NA", None])
        self.assertEqual(cells[2]["cache"], "absent")
        self.assertEqual(cells[6]["cache"], "present")
        self.assertEqual(cells[5]["currency"], "EUR")
        self.assertEqual(cells[5]["display"], "€1.25")
        self.assertEqual(cells[-1]["kind"], "missing")

    def test_merge_conflict_diagnostics(self):
        make_ods(self.path, '<table:table-row><table:table-cell table:number-columns-spanned="2"/>'
                 '<table:table-cell/><table:covered-table-cell/></table:table-row>')
        b, c = inspect(self.path, "Data", Window.parse("B1:C1"))["cells"]
        self.assertEqual(b["issue"], "expected-covered-cell")
        self.assertEqual(c["issue"], "covered-without-origin")

    def test_malformed(self):
        make_ods(self.path, "<table:table-row>")
        result = cli("slice", self.path, "--sheet", "Data", "--range", "A1")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_dense_oracle(self):
        # Generate small dense coordinates independently while writing their run encoding.
        rng = random.Random(20261201)
        rows, dense = [], []
        for row_index in range(12):
            row_count = rng.randint(1, 4)
            values, cells = [], []
            for k in range(rng.randint(1, 7)):
                value = rng.choice(["0", "& text", "NA", "012", "2026-12-01"])
                count = rng.randint(1, 5)
                values.extend([value] * count)
                cells.append(f'<table:table-cell table:number-columns-repeated="{count}" office:value-type="string">'
                             f'<text:p>{escape(value)}</text:p></table:table-cell>')
            dense.extend([values] * row_count)
            rows.append(f'<table:table-row table:number-rows-repeated="{row_count}">{"".join(cells)}</table:table-row>')
        make_ods(self.path, "".join(rows))
        window = Window.parse("B2:Z40")
        actual = [c.get("value") for c in inspect(self.path, "Data", window)["cells"]]
        expected = [dense[r][c] if r < len(dense) and c < len(dense[r]) else None
                    for r in range(1, 40) for c in range(1, 26)]
        self.assertEqual(actual, expected)
