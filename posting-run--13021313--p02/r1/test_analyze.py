"""Synthetic audit fixtures use the entire protocol matrix without running the benchmark."""
from collections import Counter
import io
import csv
import json
import unittest

from analyze import (CACHES, CODECS, ROUNDS, SEED, cache_sample, collect, csv_text, paired,
                     schedules, tables, validate_summary)


def fixture():
    queries = [{"id": f"q{i}", "terms": [f"t{i}"] if i < 8 else [f"t{i}", "shared"],
                "family": "term" if i < 8 else "and"} for i in range(16)]
    answers = {q["id"]: [17] for q in queries}
    files = {(c, t): (32, 28, 1) for q in queries for t in q["terms"] for c in CODECS}
    env = {"page_bytes": 4096, "universe": 1948}
    rows = []
    for r, p, q, seq in schedules(queries, ROUNDS, SEED):
        size = len(q["terms"])
        for cpos, (codec, cache) in enumerate(seq, 1):
            t = r + 100
            row = dict(round=str(r), query_id=q["id"], codec=codec, cache=cache, query_position=str(p),
                       condition_position=str(cpos), family=q["family"], terms_json=json.dumps(q["terms"]),
                       files=str(size), file_bytes=str(size*32), directory_header_bytes=str(size*28),
                       logical_payload_bytes=str(size*4), hits="1", exact_ordered_match="1",
                       minor_faults="0", major_faults="0", resident_per_file_json=json.dumps([int(cache=="hot")]*size),
                       pages_per_file_json=json.dumps([1]*size), total_pages=str(size),
                       resident_pages=str(size if cache=="hot" else 0), cache_verified="1", cache_error="",
                       advice_calls=str(size if cache=="cold" else 0), observed_elapsed_ns=str(t), elapsed_ns=str(t))
            rows.append(row)
    return rows, queries, env, files, answers


class AnalyzerTests(unittest.TestCase):
    def test_rejects_missing_duplicate_and_mutations(self):
        rows, *args = fixture()
        bad = [rows[:-1], rows[:-1]+[rows[0]]]
        for field, value in (("terms_json",'["wrong"]'), ("cache_verified","0"), ("hits","0"),
                             ("logical_payload_bytes","0"), ("condition_position","7"),
                             ("exact_ordered_match","0"), ("file_bytes","9999999")):
            bad.append([dict(rows[0], **{field: value})]+rows[1:])
        for i, data in enumerate(bad):
            with self.subTest(i=i), self.assertRaises(ValueError):
                collect(data, *args)

    def test_eligible_pairs_and_tail(self):
        rows, queries, env, files, answers = fixture()
        for row in rows:
            if row["query_id"] != "q0" or row["cache"] != "cold" or row["codec"] != "fill":
                continue
            if int(row["round"]) >= 12:
                row.update(resident_pages="1", resident_per_file_json="[1]", cache_verified="0", elapsed_ns="")
        cells, counts = collect(rows, queries, env, files, answers)
        self.assertEqual(sum(counts.values()), 1436)
        results, pairs = tables(queries, answers, files, cells, env)
        self.assertEqual((len(results),len(pairs)), (96,32))
        target = next(x for x in results if (x["query"],x["codec"],x["cache"]) == ("q0","fill","cold"))
        self.assertEqual((target["verified"], target["excluded"], target["p50_ns"],target["p95_ns"]), (11,4,106,111))
        self.assertEqual(next(p for p in pairs if (p["query"],p["cache"])==("q0","cold"))["paired"],11)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(csv_text(results))))),96)

    def test_cache_failures(self):
        rows, *_ = fixture()
        hot = next(x for x in rows if x["cache"] == "hot" and x["files"]=="2")
        cold = next(x for x in rows if x["cache"] == "cold" and x["files"]=="2")
        for row, residents in [(hot,"[1,0]"),(cold,"[0,1]")]:
            edited = dict(row, resident_per_file_json=residents,resident_pages="1")
            with self.assertRaisesRegex(ValueError, "cache verification"):
                cache_sample(edited,[32,32],4096)
            self.assertIsNone(cache_sample(dict(edited,cache_verified="0",elapsed_ns=""),[32,32],4096))
        unknown = dict(cold,resident_per_file_json="[null,0]",resident_pages="",cache_verified="0",
                       elapsed_ns="",cache_error="mincore failed")
        self.assertIsNone(cache_sample(unknown,[32,32],4096))
        with self.assertRaises(ValueError):
            cache_sample(dict(unknown,cache_error=""),[32,32],4096)

    def test_same_round_ratio_boundaries_and_ties(self):
        g = dict.fromkeys(range(15),100)
        for value, votes, verdict in [(90,12,"fill"),(110,12,"gap"),(91,15,"unresolved"),
                                      (109,15,"unresolved"),(50,11,"unresolved")]:
            f={r:value if r<votes else 100 for r in g}
            self.assertEqual(paired(g,f)["latency_direction"],verdict)
        self.assertEqual(paired({0:1,1:1000,2:1000},{0:1,1:1,2:1000})["median_fill_over_gap"],1)
        self.assertEqual(paired({0:None,1:10},{0:10,1:None})["paired"],0)
        f={r:90 if r<12 else None for r in g}
        self.assertEqual(paired(g,f)["latency_direction"],"fill")

    def test_summary_disagrees_with_rows(self):
        available = Counter({(c,m):240 for c in CODECS for m in CACHES})
        entries = [dict(codec=c,cache=m,attempted=240,verified=v,fraction=1.)
                   for (c,m),v in available.items()]
        summary=dict(observations=1440,exact_ordered_matches=1440,availability=entries)
        validate_summary(summary,available)
        for bad in (entries[1:], entries[:-1]+[entries[0]], [dict(entries[0],verified=239)]+entries[1:]):
            with self.assertRaises(ValueError):
                validate_summary(dict(summary,availability=bad),available)


if __name__ == "__main__":
    unittest.main()
