import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]


class BatchQueries(unittest.TestCase):
    def test_good_queries_after_invalid_record_are_still_issued(self):
        requests = [dict(op="count", text="Commons"), dict(op="locate", hex="xyz"),
                    dict(op="locate", text="Commons")]
        result = subprocess.run([sys.executable, str(HERE/"shelf.py"), "batch", str(HERE/"examples/cc0.bws")],
                                input="".join(json.dumps(q)+"\n" for q in requests),
                                capture_output=True, text=True)
        rows = [json.loads(row) for row in result.stdout.splitlines()]
        self.assertEqual([row["line"] for row in rows], [1, 2, 3])
        self.assertEqual(rows[0]["count"], 4)
        self.assertIn("error", rows[1])
        self.assertEqual(rows[2]["offsets"], [9, 1000, 1311, 6925])
        self.assertEqual(result.returncode, 2)

    def test_empty_pattern_is_distinct_from_missing_pattern(self):
        with (HERE/"examples/cc0-1.0.txt").open("rb") as file:
            expected = len(file.read()) + 1
        result = subprocess.run([sys.executable, str(HERE/"shelf.py"), "batch", str(HERE/"examples/cc0.bws")],
                                input='{"op":"count","text":""}\n{"op":"count"}\n', capture_output=True, text=True)
        rows = list(map(json.loads, result.stdout.splitlines()))
        self.assertEqual(rows[0]["count"], expected)
        self.assertIn("error", rows[1])
