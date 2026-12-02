import json
from pathlib import Path
import random
import tempfile
import unittest

from test_rota import ROOT, fixture, oracle, run_cli


class BreathTests(unittest.TestCase):
    def test_gallery_pause_boundary_and_reopening(self):
        original = ROOT/"examples/crowded.json"
        result = run_cli("breath",original)
        self.assertEqual(result.returncode,0,result.stderr)
        report=json.loads(result.stdout)
        self.assertEqual((report["at_ms"],report["minimum_delay_ms"]),(720,50))
        self.assertEqual(report["one_ms_shorter"]["status"],"impossible")
        self.assertEqual(report["one_ms_shorter"]["at_ms"],769)
        saved=run_cli("breath",original,"--format","score")
        self.assertEqual(saved.returncode,0,saved.stderr)
        score=json.loads(saved.stdout)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"new.json";path.write_text(saved.stdout)
            chart=run_cli("plan",path)
            self.assertEqual(chart.returncode,0,chart.stderr)
            self.assertEqual(json.loads(chart.stdout)["changes"],report["changes"])
            self.assertEqual(score["notes"][2]["hold_ms"],900)

    def test_saturation_cannot_fix_internal_chord(self):
        s=fixture([(0,2,"X"),(1,1,"A"),(1,1,"B"),(1,1,"C")])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"score";p.write_text(json.dumps(s))
            report=run_cli("breath",p)
            self.assertEqual(report.returncode,1,report.stderr)
            r=json.loads(report.stdout)
            self.assertEqual(r["status"],"unrepairable")
            self.assertEqual(r["at_saturation"]["reason"],"chord_capacity")
            no_score=run_cli("breath",p,"--format","score")
            self.assertEqual(no_score.stdout,"")

    def test_vary_cut_and_budget(self):
        crowded=ROOT/"examples/crowded.json"
        late=run_cli("breath",crowded,"--at-ms",1250)
        self.assertEqual(late.returncode,1,late.stderr)
        self.assertEqual(json.loads(late.stdout)["at_saturation"]["at_ms"],720)
        limited=run_cli("breath",crowded,"--budget",1)
        self.assertEqual(limited.returncode,3)
        self.assertEqual(json.loads(limited.stdout)["status"],"undetermined")
        good=run_cli("breath",ROOT/"examples/gallery.json")
        self.assertEqual(json.loads(good.stdout)["minimum_delay_ms"],0)
        self.assertEqual(run_cli("breath",crowded,"--at-ms",721).returncode,2)

    def test_random_delays_against_exhaustive_full_assignments(self):
        from breath import find_breath, shifted
        rng=random.Random(325)
        for _ in range(60):
            s=fixture([(rng.randrange(7),rng.randrange(1,4),rng.choice("ABC")) for _ in range(4)],change=rng.randrange(4))
            cut=rng.choice(s["notes"])["at_ms"]
            candidates=[k for k in range(12) if oracle(shifted(s,cut,k)) is not None]
            result=find_breath(s,cut,200000)
            self.assertEqual(result.get("minimum_delay_ms"),min(candidates) if candidates else None,s)
            self.assertEqual(result["status"]=="unrepairable",not candidates,s)

    def test_export_boundary_does_not_false_certify_never_playable(self):
        s=fixture([(10**12-1,3,"A"),(10**12,1,"B")],1,1)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"s";p.write_text(json.dumps(s))
            result=run_cli("breath",p)
            self.assertEqual(result.returncode,3,result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"],"timestamp_limit")
