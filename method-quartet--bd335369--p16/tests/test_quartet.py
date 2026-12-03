import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import quartet


def sample(filename="exhibition.json"):
    return quartet.read_json(ROOT / "examples" / filename)


def records(report):
    return [row["text"] for row in report["events"] if row["event"] == "record"]


class ExecutionTests(unittest.TestCase):
    def test_handwritten_full_trace(self):
        report = quartet.evaluate(sample())
        self.assertEqual(report["value"], "校样〈馆藏【器物［纸签］】〉")
        self.assertEqual(records(report), (ROOT / "examples/ten-marks.txt").read_text().splitlines())
        expected = [
            ("enter", "proof", 0), ("next", "proof", 0),
            ("enter", "typeset", 1), ("next", "typeset", 1),
            ("enter", "check-mark", 2), ("return", "check-mark", 2),
            ("enter", "check-metadata", 2), ("return", "check-metadata", 2),
            ("enter", "vessel-caption", 2), ("next", "vessel-caption", 2),
            ("enter", "paper-caption", 3), ("return", "paper-caption", 3),
            ("return", "vessel-caption", 2), ("enter", "archive", 2),
            ("return", "archive", 2), ("enter", "log-print", 2),
            ("return", "log-print", 2), ("return", "typeset", 1), ("return", "proof", 0)]
        self.assertEqual([(e["event"], e["method"], e["depth"]) for e in report["events"]
                          if e["event"] != "record"], expected)

    def test_cross_specializations(self):
        spec = sample()
        first = quartet.evaluate(spec)
        spec["order"].reverse()
        other = quartet.evaluate(spec)
        self.assertEqual(first["groups"]["primary"], ["vessel-caption", "paper-caption"])
        self.assertEqual(other["groups"]["primary"], ["paper-caption", "vessel-caption"])
        self.assertEqual(other["value"], "校样〈馆藏【纸签】〉")
        self.assertNotIn("加入器物信息", records(other))
        spec["methods"].reverse()
        self.assertEqual(other["events"], quartet.evaluate(spec)["events"])

    def test_matching_examined_all_axes(self):
        spec = sample()
        spec["args"] = ["Painting", "Audio"]
        report = quartet.evaluate(spec)
        rejected = next(m for m in report["candidates"] if m["id"] == "proof")
        self.assertEqual(rejected["distances"], [None, None])
        self.assertEqual(len(rejected["rejected"]), 2)
        self.assertEqual(report["value"], "馆藏【口述】")

    def test_three_axis_precedence(self):
        spec = sample("closed-case.json")
        spec["parameters"].append({"name": "room", "classes": {"Room": None, "Vault": "Room"}})
        spec["order"] = ["room", "case", "visitor"]
        spec["args"] = ["LoanCase", "Registrar", "Vault"]
        spec["methods"] = [{"id": label, "group": "primary", "on": sig, "body": [{"value": label}]}
                           for label, sig in [("case", ["LoanCase","Visitor","Room"]),
                                              ("visitor", ["Case","Registrar","Room"]),
                                              ("room", ["Case","Visitor","Vault"])]]
        self.assertEqual(quartet.evaluate(spec)["groups"]["primary"], ["room","case","visitor"])

    def test_around_cut_edit(self):
        spec = sample("closed-case.json")
        cut = quartet.evaluate(spec)
        self.assertEqual((cut["value"], records(cut)), ("展柜封存", ["查验借展期限"]))
        self.assertEqual({e["method"] for e in cut["events"]}, {"embargo"})
        spec["methods"][0]["body"][-1] = {"next": True}
        opened = quartet.evaluate(spec)
        self.assertEqual((opened["value"], records(opened)), ("已打开", ["查验借展期限","借钥匙","登记开柜"]))

    def test_missing_primary_even_with_short_circuit(self):
        spec = sample("closed-case.json")
        spec["methods"] = spec["methods"][:1]
        report = quartet.evaluate(spec)
        self.assertEqual(report["events"], [])
        self.assertEqual(report["error"]["code"], "no-primary-method")
        spec["methods"].clear()
        self.assertEqual(quartet.evaluate(spec)["error"]["code"], "no-applicable-method")

    def test_missing_next_stops_auxiliaries(self):
        spec = sample()
        spec["args"] = ["Vessel", "Medium"]
        report = quartet.evaluate(spec)
        self.assertEqual(report["error"]["code"], "no-next-method")
        self.assertEqual(report["events"][-1], dict(event="next", method="vessel-caption", depth=1))
        self.assertNotIn("存档版式", records(report))

    def test_structural_errors(self):
        for code, change in [
                ("duplicate-signature", lambda s: s["methods"].append(dict(s["methods"][0], id="again"))),
                ("next-qualifier", lambda s: s["methods"][2]["body"].append({"next": True})),
                ("next-arguments", lambda s: s["methods"][0]["body"].append({"next": ["Vessel"]})),
                ("class-cycle", lambda s: s["parameters"][0]["classes"].update(CollectionObject="Vessel")),
                ("precedence-order", lambda s: s.update(order=["object", "object"])),
                ("unknown-parent", lambda s: s["parameters"][0]["classes"].update(Vessel="Missing")),
                ("arity", lambda s: s.update(args=[]))]:
            with self.subTest(code=code):
                spec = sample()
                change(spec)
                with self.assertRaises(quartet.Diagnostic) as error:
                    quartet.evaluate(spec)
                self.assertEqual(error.exception.code, code)

    def test_deep_primary_chain(self):
        classes = {"C0": None}
        methods = [dict(id="base", group="primary", on=["C0"], body=[{"value":"done"}])]
        for i in range(1, 1100):
            classes[f"C{i}"] = f"C{i-1}"
            methods.append(dict(id=f"m{i}", group="primary", on=[f"C{i}"], body=[{"next": True}]))
        report = quartet.evaluate(dict(generic="long", parameters=[dict(name="x", classes=classes)],
                                       order=["x"], args=["C1099"], methods=methods))
        self.assertEqual(report["value"], "done")
        self.assertEqual(len(report["events"]), 3299)


class RecordTests(unittest.TestCase):
    def cli(self, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = quartet.main(list(map(str, args)))
        return code, json.loads(output.getvalue())

    def test_success_failure_and_tampering(self):
        src = ROOT / "examples/exhibition.json"
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "call.json"
            for args, expected in [([], 0), (["--args","Vessel","Medium"], 1)]:
                code, output = self.cli("run", src, *args, "--json", "--record", dest)
                self.assertEqual(code, expected)
                self.assertEqual(self.cli("replay", dest, "--json"), (0, output))
            obj = quartet.read_json(dest)
            obj["report"]["events"].pop()
            dest.write_text(json.dumps(obj))
            code, result = self.cli("replay", dest, "--json")
            self.assertEqual((code, result["error"]["code"]), (2,"replay-mismatch"))

    def test_first_mismatch_includes_typed_sides_and_absence(self):
        saved = quartet.read_json(ROOT / "evidence/exhibition-call.json")
        variants = [
            (lambda r: r["events"][0].update(depth=False),
             "report.events[0].depth", {"present": True, "value": False}, {"present": True, "value": 0}),
            (lambda r: r["events"][0].pop("depth"),
             "report.events[0].depth", {"present": False}, {"present": True, "value": 0}),
            (lambda r: r["events"].append(None),
             "report.events[29]", {"present": True, "value": None}, {"present": False}),
            (lambda r: r.update({"unexpected.key": None}),
             'report["unexpected.key"]', {"present": True, "value": None}, {"present": False})]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "changed.json"
            for mutate, field, left, right in variants:
                with self.subTest(path=field):
                    changed = json.loads(json.dumps(saved))
                    mutate(changed["report"])
                    path.write_text(json.dumps(changed))
                    code, result = self.cli("replay", path, "--json")
                    self.assertEqual(code, 2)
                    self.assertEqual(json.dumps(result["error"]["difference"], sort_keys=True),
                                     json.dumps(dict(path=field, recorded=left, recomputed=right), sort_keys=True))

    def test_compare_witness_and_after_direction(self):
        src = ROOT / "examples/native-quartet.json"
        code, comparison = self.cli("compare", src, "--order", "y", "x", "--json")
        self.assertEqual(code, 0)
        moves = {row["group"]: row for row in comparison["first_changed_position"]}
        self.assertEqual(set(moves), {"before", "primary", "after"})
        self.assertEqual(comparison["original"]["value"], "<[A(B)]>")
        self.assertEqual(comparison["alternate"]["value"], "<[B]>")
        self.assertNotIn("primary-a", comparison["alternate"]["entered"])
        for group, row in moves.items():
            self.assertEqual(row["position"], 1)
            self.assertEqual(row["original_reason"]["parameter"], "x")
            self.assertEqual(row["alternate_reason"]["parameter"], "y")
            self.assertEqual(row["original"], group + ("-b" if group == "after" else "-a"))

    def test_compare_unchanged_order_and_dispatch_errors(self):
        src = ROOT / "examples/native-quartet.json"
        code, comparison = self.cli("compare", src, "--args", "a1", "b2", "--order", "x", "y", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(comparison["original"], comparison["alternate"])
        self.assertEqual(comparison["original"]["error"]["code"], "no-next-method")
        self.assertEqual(comparison["first_changed_position"], [])
        self.assertEqual(self.cli("compare", src, "--order", "x", "x", "--json")[0], 2)

    def test_duplicate_keys_and_input_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "copy.json"
            src.write_text('{"x":1,"x":2}')
            self.assertEqual(self.cli("run", src, "--json")[1]["error"]["code"], "duplicate-key")
            src.write_text(json.dumps(sample()))
            self.assertEqual(self.cli("run", src, "--json","--record",src)[1]["error"]["code"], "record-path")
