import json
from pathlib import Path
import unittest

from loom import analyze, graph, InputError

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def model(name):
    return graph(json.loads((EXAMPLES / name).read_text()))


class Core(unittest.TestCase):
    def test_real_multiple_inheritance(self):
        report = analyze(model("stream.json"), "Writer", "write", trace=True)
        self.assertEqual(report["order"], ["Writer", "Audit", "Compress", "Store", "object"])
        self.assertEqual(report["providers"], ["Audit", "Compress", "Store"])
        self.assertEqual(report["trace"]["steps"][1]["blocked"][0]["head"], "Store")

    def test_failed_certificate(self):
        report = analyze(model("conflict.json"), "Writer", None, trace=False)
        self.assertEqual(report["kind"], "precedence-conflict")
        rows = report["remaining"]
        self.assertEqual(set(row[0] for row in rows.values()), {b["head"] for b in report["blocked"]})
        for block in report["blocked"]:
            self.assertTrue(all(block["head"] in rows[w["row"]][1:] for w in block["by"]))

    def test_cycle_has_closed_path(self):
        result = analyze(graph({"classes": {"Entry": ["A"], "A": ["B"], "B": ["A"]}}), "Entry")
        self.assertEqual(result["cycle"], ["A", "B", "A"])

    def test_duplicate_distinct_from_missing(self):
        for bases, code in [(["B", "B"], "duplicate-base"), (["C"], "unknown-base")]:
            result = analyze(graph({"classes": {"A": bases, "B": []}}), "A")
            self.assertEqual(result["kind"], code)

    def test_bare_object(self):
        self.assertEqual(analyze(graph({"classes": {}}), "object")["order"], ["object"])

    def test_reject_schema_typo(self):
        with self.assertRaises(InputError):
            graph({"classes": {"C": {"method": ["write"]}}})


if __name__ == "__main__":
    unittest.main()
