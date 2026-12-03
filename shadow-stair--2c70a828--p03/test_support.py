import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from audit_rows import audit
from support_distance import from_document


class SupportTests(unittest.TestCase):
    def test_k44_matches_degree_bound_without_clique_assumption(self):
        doc = json.loads(Path("examples/k44.json").read_text())
        result = from_document(doc)
        self.assertEqual(result["support_distance_counts"], {4: 8})
        self.assertEqual(len(result["nearest_family"]), 16)
        self.assertEqual(len(result["chosen_shadow"]), 7)
        # Adding ambient isolated vertices must not give a false distance 0.
        doc["n"] = 9
        self.assertEqual(from_document(doc)["nearest_distance"], 4)

    def test_triple_path_and_certificate_lower_bound(self):
        doc = json.loads(Path("examples/triples.json").read_text())
        result = from_document(doc)
        self.assertEqual(result["support_distance_counts"], {2: 7, 3: 63, 4: 78, 5: 32})
        family = {tuple(s) for s in doc["family"]}
        for change in result["replacements"]:
            family.remove(tuple(change["remove"]))
            new = tuple(change["add"])
            self.assertNotIn(new, family)
            family.add(new)
        self.assertEqual(family, set(result["nearest_family"]))
        self.assertEqual({s for member in family for s in combinations(member, 2)},
                         set(result["chosen_shadow"]))
        self.assertEqual(len(result["replacements"]), min(result["support_distance_counts"]))

    def test_degenerate_and_invalid_inputs(self):
        self.assertEqual(from_document({"n": 4, "k": 1, "family": []})["minimum_shadow"], 0)
        self.assertEqual(from_document({"n": 4, "k": 1, "family": [[3]]})["shadow"], [()])
        for doc in [{"n": 5, "k": 2, "family": [[1, 2], [2, 1]]},
                    {"n": 5, "k": 2, "family": [[1, True]]},
                    {"n": 5, "k": 2, "family": [[3, 3]]},
                    {"n": 5, "k": 2, "family": [[2, 6]]},
                    {"n": 8, "k": 3, "family": list(map(list, combinations(range(1, 6), 3)))},
                    {"n": 5, "family": []}, None]:
            with self.assertRaises(ValueError):
                from_document(doc)

    def test_registered_corpus_and_corruption(self):
        self.assertEqual(audit("evidence/v1/families.csv.gz")["verified_families"], 41011)
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "broken.csv.gz"
            with gzip.open("evidence/v1/families.csv.gz", "rt") as data, gzip.open(file, "wt") as bad:
                reader = csv.DictReader(data)
                writer = csv.DictWriter(bad, reader.fieldnames)
                writer.writeheader()
                row = next(reader)
                row["bfs_distance"] = "1"
                writer.writerow(row)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                audit(file)

    def test_cli_reads_file_and_reports_shape_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "input.json"
            for value, expected in [([], 2), ({"n": 4, "k": 2, "family": [[3, 1]]}, 0)]:
                file.write_text(json.dumps(value))
                run = subprocess.run([sys.executable, "-B", "shadow.py", "family", str(file)],
                                     text=True, capture_output=True)
                self.assertEqual(run.returncode, expected)
                if expected == 0:
                    self.assertEqual(json.loads(run.stdout)["nearest_distance"], 0)
