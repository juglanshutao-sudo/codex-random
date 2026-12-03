import csv
import io
import json
from pathlib import Path
import unittest

from meteor import analyze, render


class Handover(unittest.TestCase):
    def test_labels_follow_records(self):
        raw = Path("evidence/v2/shift-handover.csv").read_bytes()
        for level, label in ((.95, "95%"), (.9999, "99.99%"), (.9999999999999999, "99.99999999999999%")):
            report = analyze(raw, level)
            text = render(report, "table")
            self.assertIn(label, text.splitlines()[0])
            self.assertIn("within-group exposure share", text)
            rows = text.split("within-group exposure share")[1].splitlines()[1:]
            for line, group, share in zip(rows, ("Lin / GEM", "Mei / GEM", "Lin / URS", "Lin / GEM"),
                                         ("50.00%", "100.00%", "100.00%", "50.00%"), strict=True):
                self.assertIn(group, line)
                self.assertIn(share, line)

    def test_notes_follow_phase_across_exports(self):
        raw = Path("examples/leonids-1999.csv").read_bytes()
        report = analyze(raw.replace(b"outburst,", b"P1,").replace(b",post,", b",P2,"))
        parsed = json.loads(render(report, "json"))
        for kind in ("groups", "segments"):
            column = "model_notes" if kind == "groups" else "model_note"
            csv_rows = list(csv.DictReader(io.StringIO(render(report, kind))))
            for record, csv_record in zip(parsed[kind], csv_rows, strict=True):
                note = record[column]
                exported = json.loads(csv_record[column]) if kind == "groups" else csv_record[column]
                self.assertEqual(note, exported)
                self.assertEqual(bool(note), record["period"] == "P1")
        self.assertEqual(render(report, "table").count("deficit of faint Leonids"), 4)
