import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_cli import PROJECT, run


class ChoicesTests(unittest.TestCase):
    def setUp(self):
        self.source = (PROJECT / "examples/lord-howe.org").read_text()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.choices = Path(self.directory.name) / "choices.json"

    def generate(self, source=None):
        result = run(self.source if source is None else source, tz="Australia/Lord_Howe", fmt="choices")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def save(self, form):
        self.choices.write_text(json.dumps(form))

    def replay(self, source=None, zone="Australia/Lord_Howe"):
        return run(self.source if source is None else source, "--choices", str(self.choices), tz=zone)

    def test_reviewer_case_mixed_choices_and_overlap_provenance(self):
        form = self.generate()
        self.assertEqual([r["line"] for r in form["records"]], [4, 6])
        form["records"][0]["select"]["start"] = "earlier"
        form["records"][1]["select"]["start"] = "later"
        self.save(form)
        output = self.replay()
        self.assertEqual(output.returncode, 0, output.stderr)
        report = json.loads(output.stdout)
        self.assertEqual(report["totals"], dict(worked=150, logged=210, exclusive=100, contested=50, excess=60))
        self.assertEqual([(s["lines"], s["seconds"]) for s in report["segments"] if len(s["lines"]) > 1],
                         [([2, 4], 2100), ([2, 4, 6], 600), ([2, 4], 300)])
        self.assertEqual({r["line"]: r["fold_choices"] for r in report["entries"] if r.get("fold_choices")},
                         {4: {"start": "earlier"}, 6: {"start": "later"}})
        self.assertEqual([d["line"] for d in report["diagnostics"] if d["code"] == "nonexistent"], [8])

    def test_two_repeated_endpoints_and_partially_resolved_record(self):
        src = "* Actual shift\nCLOCK: [2024-04-07 01:50]--[2024-04-07 01:40]"
        form = self.generate(src)
        picks = form["records"][0]["select"]
        self.assertEqual(picks, dict(start=None, end=None))
        picks["start"] = "earlier"
        self.save(form)
        self.assertEqual(json.loads(self.replay(src).stdout)["entries"], [])
        picks["end"] = "later"
        self.save(form)
        self.assertEqual(json.loads(self.replay(src).stdout)["totals"]["worked"], 20)

    def test_refuses_unverified_choices_before_printing_any_totals(self):
        form = self.generate()
        form["records"][0]["select"]["start"] = "earlier"
        self.save(form)
        changed_sources = [self.source.replace("Handover", "Meeting"), self.source.replace("01:50", "01:51"),
                           "# inserted\n" + self.source]
        for source in changed_sources:
            result = self.replay(source)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(self.replay(zone="Australia/Sydney").returncode, 2)
        form["records"][0]["line"] = 6
        self.save(form)
        self.assertEqual(self.replay().returncode, 2)
        form["records"][0]["line"] = 4
        form["records"][0]["select"]["end"] = "later"
        self.save(form)
        self.assertEqual(self.replay().returncode, 2)

    def test_candidate_interpretations_explain_offsets_durations_and_cached_annotation(self):
        form = self.generate()
        first, second = [row["candidates"] for row in form["records"]]
        self.assertEqual([(a["select"], a["seconds"], a["matches_annotation"]) for a in first],
                         [({"start": "earlier"}, 3000, True), ({"start": "later"}, 1200, False)])
        self.assertTrue(first[0]["start"].endswith("+11:00"))
        self.assertTrue(first[1]["start"].endswith("+10:30"))
        self.assertEqual([a["matches_annotation"] for a in second], [False, True])
        self.assertEqual(form["records"][0]["select"], {"start": None})
        self.save(form)
        self.assertEqual(json.loads(self.replay().stdout)["totals"]["logged"], 150)

    def test_candidate_pairs_keep_distinct_offsets_even_for_equal_durations(self):
        src = "* Shift\nCLOCK: [2024-04-07 01:35]--[2024-04-07 01:45]"
        form = self.generate(src)
        candidates = form["records"][0]["candidates"]
        self.assertEqual([(a["select"], a["seconds"]) for a in candidates], [
            ({"start": "earlier", "end": "earlier"}, 600),
            ({"start": "earlier", "end": "later"}, 2400),
            ({"start": "later", "end": "later"}, 600),
        ])
        self.assertTrue(all(a["matches_annotation"] is None for a in candidates))
        candidates[0]["seconds"] = 2400
        self.save(form)
        result = self.replay(src)
        self.assertEqual((result.returncode, result.stdout), (2, ""))
