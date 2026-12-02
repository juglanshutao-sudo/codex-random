import array
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

from test_ledger import call, EX, ROOT
import ledger
import peak_trace


def run_qc(work, filename, output, previous=None):
    with (EX / "delivery.csv").open() as f:
        row = next(csv.DictReader(f))
    row.update(file=filename, language="")
    manifest = work / "one.csv"
    with manifest.open("w", newline="") as f:
        writer = csv.DictWriter(f, row)
        writer.writeheader()
        writer.writerow(row)
    args = [] if previous is None else ["--previous", str(previous)]
    run = subprocess.run([sys.executable, "-B", str(ROOT / "ledger.py"), str(manifest), str(EX / "profiles.json"),
                          str(work / output), *args], capture_output=True, text=True)
    return run, work / output / "ledger.json"


class ReplacementTest(unittest.TestCase):
    def test_same_path_replacement_and_unchanged(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            media = work / "ident.mka"
            shutil.copyfile(EX / "media/harbor-ident.mka", media)
            run, first = run_qc(work, media.name, "issued")
            self.assertEqual(run.returncode, 0, run.stderr)
            before = hashlib.sha256(media.read_bytes()).hexdigest()
            item = json.loads(first.read_text())["rows"][0]
            self.assertEqual(item.get("source_sha256"), before)
            run, second = run_qc(work, media.name, "same", first)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(second.read_text())["rows"][0]["source_comparison"], "unchanged")
            shutil.copyfile(EX / "media/peak.flac", media)
            run, third = run_qc(work, media.name, "replaced", first)
            self.assertEqual(run.returncode, 1, run.stderr)
            item = json.loads(third.read_text())["rows"][0]
            self.assertEqual(item["source_comparison"], "replaced")
            self.assertEqual(item["previous_sha256"], before)
            self.assertEqual(item["source_sha256"], hashlib.sha256(media.read_bytes()).hexdigest())
            self.assertIn("SOURCE_REPLACED", item["issues"])
            self.assertIn("TRUE_PEAK_HIGH", item["issues"])

    def test_source_mutation_invalidates_the_measured_values(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            file = work / "changing.flac"
            shutil.copyfile(EX / "media/peak.flac", file)
            row = dict.fromkeys(ledger.FIELDS, "")
            row.update(file=file.name, integrated_lufs=-22.79, issues=[])
            cache = {}
            ledger.bind_source(row, file, cache, {})
            file.write_bytes(b"replacement")
            ledger.recheck_sources([row], work / "manifest.csv", cache)
            self.assertEqual(row["issues"], ["SOURCE_UNSTABLE"])
            self.assertNotIn("source_sha256", row)
            self.assertNotIn("integrated_lufs", row)

    def test_frozen_v1_baseline_has_unknown_identity(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            shutil.copyfile(EX / "media/harbor-ident.mka", work / "copy.mka")
            run, report = run_qc(work, "copy.mka", "qc", ROOT / "evidence/v1-handoff/ledger.json")
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(report.read_text())["rows"][0]["source_comparison"], "no_prior_identity")


def make_stereo_fixture(path):
    rate = 48000
    spans = [(0.34, 0.36), (0.73, 0.75), (1.01, 1.03)]
    pcm = array.array("h")
    for index in range(round(1.037 * rate)):
        sec = index / rate
        envelope = 0
        for left, right in spans:
            if left <= sec < right:
                envelope = min(1, (sec-left)/0.003, (right-sec)/0.003)
        tone = 0.97 * envelope * math.sin(2 * math.pi * 12000 * sec + math.pi / 4)
        pcm.extend((0, round(32767*tone)))
    if sys.byteorder == "big":
        pcm.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, rate, 0, "NONE", ""))
        f.writeframes(pcm.tobytes())


class LocalizationTest(unittest.TestCase):
    def test_stereo_intersample_bursts_including_partial_tail(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            make_stereo_fixture(work / "stereo.wav")
            run, report = run_qc(work, "stereo.wav", "qc")
            self.assertEqual(run.returncode, 1, run.stderr)
            row = json.loads(report.read_text())["rows"][0]
            self.assertLess(float(row["raw"]["sample_peak_dbfs"]), -3)
            self.assertGreater(row["true_peak_dbtp"], -1)
            self.assertIn("peak_trace", row)
            trace = row["peak_trace"]
            self.assertEqual(trace["state"], "located")
            self.assertEqual(trace["windows_scanned"], 11)
            self.assertEqual([(e["start_s"], e["end_s"], e["channels"]) for e in trace["events"]],
                             [(0.3,0.4,[2]), (0.7,0.8,[2]), (1.0,1.037,[2])])
            self.assertAlmostEqual(trace["local_max_dbtp"], row["true_peak_dbtp"], delta=0.1)
            with (report.parent / "peak-events.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 3)

    def test_contiguous_windows_merge_and_unconfirmed_local_crossing(self):
        windows = [(0,19200,{1:-0.8,2:-2}), (19200,38400,{1:-2,2:-0.4}), (38400,45000,{1:-4,2:-3})]
        found = peak_trace.summarize(windows, -1)["events"]
        self.assertEqual(found, [{"start_s":0.0,"end_s":0.2,"channels":[1,2],"local_peak_dbtp":-0.4,
                                  "worst_window_start_s":0.1}])
        missing = peak_trace.summarize(windows, -0.4)
        self.assertEqual(missing["state"], "no_local_crossing")
        self.assertEqual(missing["events"], [])

    def test_global_contract_is_separate_from_local_suggestions(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            out = work / "qc"
            result = call(EX / "delivery.csv", EX / "profiles.json", out)
            self.assertEqual(result.returncode, 1)
            rows = json.loads((out/"ledger.json").read_text())["rows"]
            self.assertTrue(all("peak_trace" not in row for row in rows if "TRUE_PEAK_HIGH" not in row["issues"]))
            self.assertIn("peak_trace", rows[5])
            events = rows[5]["peak_trace"]["events"]
            self.assertEqual([(e["start_s"], e["end_s"]) for e in events], [(2.0,2.1)])


if __name__ == "__main__":
    unittest.main()
