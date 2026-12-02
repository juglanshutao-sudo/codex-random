import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from quarry import analyze

ROOT = Path(__file__).resolve().parents[1]


class QuarryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def inputs(self, groups):
        runs = []
        for i, group in enumerate(groups, 1):
            reports = []
            for j, (scope, xml) in enumerate(group):
                name = f"run{i}_{j}.xml"
                (self.work / name).write_text(xml)
                reports.append({"scope": scope, "path": name})
            runs.append({"id": str(i), "reports": reports})
        path = self.work / "history.json"
        path.write_text(json.dumps({"runs": runs}))
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "quarry.py"), *map(str,args)],
                              capture_output=True, text=True)

    def test_demo_gates_and_saved_json(self):
        path = ROOT / "examples/history.json"
        output = self.work / "rows.json"
        run = self.cli(path, "--limit", "flaky=1", "--json", output)
        self.assertEqual(run.returncode, 1)
        self.assertIn("wave-1.xml#2", run.stdout)
        data = json.loads(output.read_bytes())
        self.assertEqual(data["counts"], {"flaky": 2, "persistent": 2, "single-failure": 0,
                                         "ambiguous": 1, "missing": 1, "skipped": 1})
        run = self.cli(path, "--limit", "flaky=2", "--json", "-")
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["tests"], data["tests"])

    def test_ambiguous_inputs_are_not_inferred(self):
        cases = ['<testcase name="one"><rerunError/></testcase>',
                 '<testcase name="two"><skipped/><error/></testcase>',
                 '<testcase name="three"><failure/><flakyFailure/></testcase>',
                 '<testcase/>', '<testcase name="foreign"><x:failure xmlns:x="other"/></testcase>']
        data, _ = analyze(self.inputs([[("A", "<testsuite>"+"".join(cases)+"</testsuite>")]]), {})
        self.assertEqual(data["counts"]["ambiguous"], 5)
        self.assertFalse(any(t["runs"]["1"]["records"][0]["attempts"] for t in data["tests"]))

    def test_scopes_suite_path_xml_namespaces_file_class_param_do_not_collide(self):
        base = '<testsuite xmlns="urn:a" name="x"><testsuite name="s"><testcase classname="c" file="f" name="a[1]"/></testsuite></testsuite>'
        group = [("A",base), ("B",base)] + [("A",base.replace(old,new)) for old,new in
                 [("urn:a","urn:b"), ('name="x"','name="y"'), ('name="s"','name="v"'),
                  ('"c"','"d"'), ('"f"','"g"'), ('[1]','[2]')]]
        data, _ = analyze(self.inputs([group]), {})
        self.assertEqual(len(data["tests"]), 8)
        self.assertFalse(any(data["counts"].values()))

    def test_missing_and_unobserved_do_not_count_as_passes(self):
        a = '<testsuite><testcase name="x"><error/></testcase></testsuite>'
        empty = '<testsuite/>'
        data,_ = analyze(self.inputs([[("A",a)], [("A",empty)], [("B",empty)]]), {})
        row = data["tests"][0]
        self.assertEqual(row["flags"], ["missing", "single-failure"])
        self.assertEqual([r["state"] for r in row["runs"].values()], ["failed","missing","unobserved"])

    def test_duplicate_from_two_shards_is_not_explicit_retry(self):
        suite = '<testsuite><testcase name="x"/></testsuite>'
        data,_ = analyze(self.inputs([[("A",suite), ("A",suite)]]), {})
        cell = data["tests"][0]["runs"]["1"]
        self.assertEqual(cell["state"], "ambiguous")
        self.assertEqual(len(cell["records"]), 2)

    def test_invalid_inputs_preserve_last_report(self):
        out = self.work / "report.json"
        out.write_text("previous")
        for xml in ["<suite/>", "<testsuite>", "<testsuite/>"]:
            result = self.cli(self.inputs([[("A",xml)]]), "--json", out)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(out.read_text(), "previous")
        self.assertEqual(self.cli(ROOT/"examples/history.json", "--limit","missing=-1").returncode, 2)

    def test_no_overwriting_inputs(self):
        path = self.inputs([[("A", '<testsuites><testcase name="x"/></testsuites>')]])
        xml = self.work / "run1_0.xml"
        for source in [path, xml]:
            before = source.read_bytes()
            self.assertEqual(self.cli(path, "--json",source).returncode, 2)
            self.assertEqual(source.read_bytes(), before)

    def test_repeat_run_and_report_rejected(self):
        path = self.inputs([[("A",'<testsuite/>')]])
        obj = json.loads(path.read_text())
        obj["runs"].append(dict(obj["runs"][0]))
        path.write_text(json.dumps(obj))
        self.assertIn("duplicate run", self.cli(path).stderr)
        obj["runs"][1]["id"] = "other"
        path.write_text(json.dumps(obj))
        self.assertIn("already used", self.cli(path).stderr)

    def test_suppression_then_failure_keeps_skip_and_single_failure(self):
        suppressed = '<testcase name="x" status="notrun" result="suppressed"/>'
        failed = '<testcase name="x"><failure/></testcase>'
        path = self.inputs([[("A", f"<testsuite>{case}</testsuite>")] for case in (suppressed, failed)])
        data, _ = analyze(path, {"flaky": 0})
        case = data["tests"][0]
        self.assertEqual(case["flags"], ["single-failure", "skipped"])
        self.assertFalse(data["gate"]["violations"])
        row = case["runs"]["1"]["records"][0]
        self.assertEqual(row["attributes"], {"status": "notrun", "result": "suppressed"})

    def test_status_agreement_and_conflicts_keep_evidence(self):
        variants = [
            ('', '', 'pass'),
            ('status="notrun"', '', 'skipped'),
            ('result="suppressed"', '', 'skipped'),
            ('status="run" result="skipped"', '<skipped/>', 'skipped'),
            ('status="notrun" result="suppressed"', '<failure message="witness"/>', 'ambiguous'),
            ('status="run" result="suppressed"', '', 'ambiguous'),
            ('status="notrun" result="completed"', '', 'ambiguous'),
            ('result="completed"', '<skipped/>', 'ambiguous'),
            ('result="unsupported"', '', 'ambiguous'),
        ]
        for attrs, children, expected in variants:
            with self.subTest(attrs=attrs, children=children):
                xml = f'<testsuite><testcase name="x" {attrs}>{children}</testcase></testsuite>'
                data, _ = analyze(self.inputs([[("A", xml)]]), {})
                cell = data["tests"][0]["runs"]["1"]
                self.assertEqual(cell["state"], expected)
                record = cell["records"][0]
                if expected == "ambiguous":
                    self.assertTrue(record["attributes"])
                    self.assertTrue(record["conflicts"])
                    self.assertFalse(record["attempts"])
                if "witness" in children:
                    self.assertEqual(record["markers"][0]["message"], "witness")

    def test_real_google_reports_multiple_assertions_are_one_failed_execution(self):
        result = self.cli(ROOT / "examples/googletest/history.json", "--limit", "flaky=0", "--json", "-")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["counts"], {"flaky":0,"persistent":1,"single-failure":1,
                                         "skipped":2,"ambiguous":0,"missing":0})
        validation = next(r for r in data["tests"] if r["identity"]["name"] == "Validation")
        for cell in validation["runs"].values():
            self.assertEqual(cell["state"], "failed")
            record = cell["records"][0]
            self.assertEqual(record["attempts"], ["failure"])
            self.assertEqual(len(record["markers"]), 2)

    def test_parallel_failures_without_reporter_evidence_remain_ambiguous(self):
        suite = '<testsuite><testcase name="x"><failure/><failure/></testcase></testsuite>'
        data, _ = analyze(self.inputs([[("A", suite)]]), {})
        row = data["tests"][0]["runs"]["1"]
        self.assertEqual(row["state"], "ambiguous")
        self.assertEqual(len(row["records"][0]["markers"]), 2)

    def test_real_surefire_retries(self):
        result = self.cli(ROOT / "examples/maven/history.json", "--limit", "flaky=0", "--json", "-")
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        seen = {row["identity"]["name"]: row["runs"]["contract"]["records"][0]["attempts"]
                for row in data["tests"]}
        self.assertEqual(seen, {"recovers": ["failure", "pass"], "exhausts": ["failure"] * 3,
                                "stable": ["pass"]})
        self.assertEqual(data["gate"]["violations"], ["flaky"])
