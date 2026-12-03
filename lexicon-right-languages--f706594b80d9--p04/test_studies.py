import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import real_study
import single_family
from study import generate


BASE = Path(__file__).resolve().parent


class EvidenceTests(unittest.TestCase):
    def test_v2_realized_doses(self):
        with (BASE / "evidence/conditions.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            case = dict(seed=int(row["seed"]), density=row["density"])
            baseline = generate(**case).words
            actual = generate(shuffle=int(row["shuffled_pct"]), **case)
            # Unique slot-initial bytes keep corresponding words aligned under sorting.
            changed = {a[:4] for a, b in zip(baseline, actual.words) if a != b}
            self.assertEqual(len(changed), int(row["changed_stems"]))
            self.assertLessEqual(len(changed), int(row["touched_stems"]))
            self.assertEqual(int(row["selected_per_slot"]), 96 * int(row["shuffled_pct"]) // 100)
        at_25 = [(int(r["touched_stems"]), int(r["changed_stems"])) for r in rows
                 if r["density"] == "dense" and r["shuffled_pct"] == "25"]
        self.assertEqual(at_25, [(80, 71), (85, 76), (75, 68)])

    def test_single_family_counterexample(self):
        early, late = single_family.run()
        self.assertEqual((late["touched_stems"], late["changed_stems"]), (96, 0))
        for key in ("corpus_sha256", "dfa_sha256", "trie_bytes", "dfa_bytes", "bytes_saved_pct"):
            self.assertEqual(early[key], late[key])
        with (BASE / "evidence/single-family.csv").open() as stream:
            self.assertEqual(list(csv.DictReader(stream)), [{k: str(v) for k, v in row.items()}
                                                           for row in (early, late)])

    def test_matched_columns_and_near_misses(self):
        orig = [b"at", b"bat", b"batten", b"bit", b"cat", b"kit", b"mat", b"net", b"to"]
        control, swaps = real_study.matched_words(orig, 11)
        self.assertGreater(swaps, 0)
        self.assertEqual(len(set(control)), len(orig))
        self.assertEqual(real_study.counted_columns(orig), real_study.counted_columns(control))
        queries, answers = real_study.workloads(control)
        self.assertEqual(sum(answers), len(control))
        self.assertEqual(len(queries), 2 * len(control))
        for q, expected in zip(queries, answers):
            self.assertEqual(q in control, expected)
            if not expected:
                self.assertTrue(any(len(w) == len(q) and sum(a != b for a, b in zip(w, q)) == 1
                                    for w in control))

    def test_reproduce_real_files_and_timing_structure(self):
        evidence = BASE / "evidence/cmudict"
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "study"
            rows = real_study.run(output, repeats=1)
            self.assertEqual((output / "files.csv").read_bytes(), (evidence / "files.csv").read_bytes())
            self.assertTrue(all(r["lookups"] == 16384 and r["hits"] == 8192 for r in rows))
            self.assertTrue(all(rows[0]["bytes_saved_pct"] > r["bytes_saved_pct"] for r in rows[1:]))
            with (output / "timings.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 8)
        with (evidence / "timings.csv").open() as stream:
            timings = list(csv.DictReader(stream))
        self.assertEqual(len({(r["corpus"], r["index"], r["repetition"]) for r in timings}), 40)
        for row in timings:
            for key in ("build_write_ns", "read_validate_ns", "query_batch_ns"):
                self.assertGreater(int(row[key]), 0)
