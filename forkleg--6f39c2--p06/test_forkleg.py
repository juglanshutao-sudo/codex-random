import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

from forkleg import NS, InputError, analyse

HERE = Path(__file__).resolve().parent
DATA = (HERE / "examples/pine-loop.xml").read_bytes()


def cli(*args, data=None):
    return subprocess.run([sys.executable, "-B", str(HERE / "forkleg.py"), *args],
                          input=data, capture_output=True)


def by_bib(rows, bib):
    return [r for r in rows if r["bib"] == bib and r["kind"] == "leg"]


class ForkLegTest(unittest.TestCase):
    def setUp(self):
        self.rows = analyse(DATA)

    def test_hand_rank_median_delta_for_every_position(self):
        a = by_bib(self.rows, "101")
        expected = [(10, 1, 3, 10, 0), (15, 2, 3, 15, 0), (25, 1, 3, 25, 0),
                    (30, 3, 3, 16, 14), (10, 1, 3, 14, -4)]
        self.assertEqual([(r["elapsed_s"], r["rank"], r["n"], r["median_s"], r["delta_s"])
                          for r in a], expected)
        self.assertEqual(by_bib(self.rows, "103")[0]["rank"], 3)
        self.assertEqual(a[1]["from_control"], a[1]["to_control"])

    def test_gap_recovers_but_unvalidated_does_not_enter_denominator(self):
        lost = by_bib(self.rows, "104")
        self.assertEqual([r["elapsed_s"] for r in lost], [9, None, None, 16, 17])
        self.assertEqual([r["reason"] for r in lost], ["result_unvalidated", "missing_punch",
                         "previous_unavailable", "result_unvalidated", "result_unvalidated"])
        extra = next(r for r in self.rows if r["kind"] == "additional")
        self.assertEqual((extra["source_time"], extra["source_ref"], extra["fork"]),
                         ("33", "C1/P4/R1/S5", ("31", "31", "35", "31")))
        self.assertTrue(all(r["rank"] is None and r["n"] == 3 for r in lost))

    def test_sibling_fork_class_dns_and_dnf(self):
        for bib in ["105", "201"]:
            self.assertTrue(all(r["n"] == 1 and r["reason"] == "no_peer"
                                for r in by_bib(self.rows, bib)))
        dns = next(r for r in self.rows if r["bib"] == "106")
        self.assertEqual((dns["kind"], dns["result_status"], dns["rank"]), ("result", "DidNotStart", None))
        dnf = by_bib(self.rows, "107")
        self.assertEqual([r["elapsed_s"] for r in dnf], [12, 18, None, None, None])

    def test_raw_clock_and_invalid_number(self):
        for raw, issue in [("9", "clock_reversed"), ("100", "after_finish"),
                           ("NaN", "time_invalid"), ("-1", "time_invalid"), ("", "time_absent")]:
            with self.subTest(raw=raw):
                rows = analyse(DATA.replace(b"<Time>25</Time>", f"<Time>{raw}</Time>".encode(), 1))
                a = by_bib(rows, "101")
                self.assertEqual((a[1]["reason"], a[2]["reason"], a[3]["elapsed_s"]),
                                 (issue, "previous_unavailable", 30))
                self.assertEqual((a[1]["n"], a[2]["n"]), (2, 2))

    def test_course_id_overrides_class_course(self):
        root = ET.fromstring(DATA)
        tag = "{" + NS[""] + "}"
        cl = root.find("ClassResult", NS)
        course = ET.SubElement(cl, tag + "Course")
        ET.SubElement(course, tag + "Id").text = "common"
        result = cl.find("PersonResult/Result", NS)
        own = ET.SubElement(result, tag + "Course")
        ET.SubElement(own, tag + "Id").text = "own"
        rows = analyse(ET.tostring(root))
        self.assertEqual((by_bib(rows, "101")[0]["n"], by_bib(rows, "102")[0]["n"]), (1, 2))

    def test_multirace_partition_and_missing_number(self):
        root = ET.fromstring(DATA)
        pr = root.find("ClassResult/PersonResult", NS)
        result = pr.find("Result", NS)
        result.set("raceNumber", "1")
        second = ET.fromstring(ET.tostring(result))
        pr.append(second)
        with self.assertRaisesRegex(InputError, "重复"):
            analyse(ET.tostring(root))
        second.set("raceNumber", "2")
        self.assertEqual([r["n"] for r in by_bib(analyse(ET.tostring(root)), "101") if r["leg"] == 1], [3, 1])
        del second.attrib["raceNumber"]
        with self.assertRaisesRegex(InputError, "显式"):
            analyse(ET.tostring(root))

    def test_fraction_tie_and_even_median(self):
        changed = DATA.replace(b"<Time>10</Time>", b"<Time>10.1</Time>", 1)
        changed = changed.replace(b"<Time>16</Time>", b"<Time>NaN</Time>", 1)
        changed = changed.replace(b"<Time>10</Time>", b"<Time>10.2</Time>", 1)
        result = cli("-", "-f", "json", data=changed)
        row = by_bib(json.loads(result.stdout, parse_float=Decimal), "101")[0]
        self.assertEqual((row["median_s"], row["delta_s"]), (Decimal("10.15"), Decimal("-0.05")))

    def test_delimited_codes_and_quoted_csv_names(self):
        modified = DATA.replace(b"<ControlCode>31</ControlCode>", b'<ControlCode>3,1</ControlCode>')
        modified = modified.replace("宁</Given>".encode(), '宁,"A"</Given>'.encode())
        js = json.loads(cli("-", "-f", "json", data=modified).stdout)
        csv_rows = list(csv.DictReader(io.StringIO(cli("-", data=modified).stdout.decode())))
        self.assertEqual(len(js), len(csv_rows))
        for j, c in zip(js, csv_rows):
            self.assertEqual(json.loads(c["fork"]), j["fork"])
            self.assertEqual(c["runner"], j["runner"])
            self.assertEqual(c["elapsed_s"], "" if j["elapsed_s"] is None else str(j["elapsed_s"]))

    def test_invalid_input_preserves_file_and_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory, "keep.csv")
            target.write_text("previous")
            for data in [b"<bad", DATA.replace(b"3.0", b"2.0"), DATA.replace(b"Complete", b"Delta"),
                         DATA.replace(b"<PersonResult>", b"<TeamResult>").replace(b"</PersonResult>", b"</TeamResult>"),
                         DATA.replace(b'status="Missing"', b'status="Surprise"')]:
                failure = cli("-", "-o", str(target), data=data)
                self.assertEqual(failure.returncode, 2)
                self.assertFalse(failure.stdout)
                self.assertNotIn(b"Traceback", failure.stderr)
                self.assertEqual(target.read_text(), "previous")
            source = Path(directory, "source.xml")
            source.write_bytes(DATA)
            self.assertEqual(cli(str(source), "-o", str(source)).returncode, 2)
            self.assertEqual(source.read_bytes(), DATA)

    def test_saved_csv_matches_demo(self):
        result = cli("-f", "csv", "-", data=DATA)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, (HERE / "examples/debrief.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
