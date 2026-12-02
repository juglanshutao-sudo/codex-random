import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from oracle import accepts
from strata import cli
from tableau import explain, parse, replay, revise, snapshot

HERE = Path(__file__).resolve().parent
LESSON = (HERE / "examples/lesson.tsv").read_text(encoding="utf-8")


class TableTests(unittest.TestCase):
    def test_lesson_critical_marks(self):
        result = explain(parse(LESSON))
        self.assertEqual(result["layers"], [["NoCoda", "Fill"], ["Parse"]])
        self.assertEqual(result["comparisons"][0]["signs"], "WL=")
        self.assertEqual(result["comparisons"][0]["deciding"], ["NoCoda"])
        self.assertEqual(result["comparisons"][-1]["rival_line"], 8)

    def test_cycle_core_drop_witnesses(self):
        table = parse((HERE / "examples/cycle.tsv").read_text())
        result = explain(table)
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(len(result["core"]), 3)
        by_line = {c.line: c.counts for group in table.groups.values() for c in group}
        pairs = [(by_line[item["winner_line"]], by_line[item["rival_line"]]) for item in result["core"]]
        for index, item in enumerate(result["core"]):
            order = [table.constraints.index(k) for k in item["order_without_this_pair"]]
            self.assertTrue(accepts(order, pairs[:index] + pairs[index+1:]))
            self.assertFalse(accepts(order, pairs))

    def test_tie_core_is_single_pair(self):
        result = explain(parse((HERE / "examples/tie.tsv").read_text()))
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["comparisons"][0]["signs"], "==")
        self.assertEqual(len(result["core"]), 1)

    def test_dominated_target(self):
        result = explain(parse("input\tcandidate\twinner\tX\na\tp\t1\t2\na\tq\t0\t1"))
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["layers"], [])

    def test_vacuous_winner_and_interleaved_rows(self):
        table = parse("input\tcandidate\twinner\tQ\na\t甲\t0\t8\nb\t甲\t1\t0\na\t乙\t1\t7")
        result = explain(table)
        self.assertEqual(result["status"], "ranked")
        self.assertEqual([(r["winner_line"], r["rival_line"]) for r in result["comparisons"]], [(4, 2)])
        self.assertEqual(explain(parse("input\tcandidate\twinner\tQ\na\t甲\t1\t7"))["layers"], [["Q"]])

    def test_redundant_observations(self):
        source = (HERE / "examples/cycle.tsv").read_text() + "/x/\t[copy]\t0\t1\t0\t0\n"
        report = explain(parse(source))
        self.assertEqual(len(report["comparisons"]), 4)
        self.assertEqual(len(report["core"]), 3)

    def test_invalid_tables(self):
        head = "input\tcandidate\twinner\tA\n"
        bad = ["", head, head.replace("winner", "A"), head + "\tq\t1\t0",
               head + "in\tq\t0\t0", head + "in\tq\t1\t0\nin\tq\t0\t1",
               head + "in\tq\t1\t0\nin\tr\t1\t1", head + "in\tq\ty\t2",
               head + "in\tq\t1\t-1", head + "in\tq\t1\t2.0", head + "in\tq\t1",
               head + "in\tq\t1\t２", head + " in\tq\t1\t2", head + "in\tq\x00\t1\t2"]
        for source in bad:
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse(source)

    def test_edit_bom_crlf_and_large_counts(self):
        source = "\ufeff" + LESSON.replace("\n", "\r\n")
        revised = revise(source, "/pa/", "[p]", [("[pa]", "Parse", "1000000000000000000000")])
        self.assertEqual(revised.count("\r\n"), source.count("\r\n"))
        self.assertTrue(revised.startswith("\ufeff"))
        self.assertEqual(parse(revised).groups["/pa/"][0].counts[1], 10**21)
        self.assertTrue(parse(revised).groups["/pa/"][1].winner)

    def test_snapshot_rejects_modified_payloads(self):
        original = snapshot(LESSON)
        self.assertEqual(replay(original), original)
        for key, val in [("format", "future"), ("sha256", ""), ("source_tsv", LESSON + "\n"),
                         ("analysis", {"status": "conflict"}), ("extra", True)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                replay({**original, key: val})

    def test_cli_atomic_edits_and_errors(self):
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            folder = Path(directory)
            src, dest = folder/"in.tsv", folder/"out.tsv"
            src.write_bytes(LESSON.encode())
            dest.write_bytes(b"previous contents")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                for bad in [["--set", "missing", "Parse", "1"], ["--winner", "missing"],
                            ["--set", "[p]", "Parse", "-1"]]:
                    self.assertEqual(cli(["revise", str(src), "--input", "/pa/", "--out", str(dest), *bad]), 2)
                self.assertEqual(dest.read_bytes(), b"previous contents")
                self.assertEqual(cli(["solve", str(src), "--save", str(src)]), 2)
                self.assertEqual(src.read_bytes(), LESSON.encode())
                src.write_bytes(b"\xff")
                self.assertEqual(cli(["solve", str(src)]), 2)

    def test_large_oracle_limit_keeps_primary_solver_usable(self):
        head = "\t".join(["input", "candidate", "winner"] + list("ABCDEFGH"))
        line = "\t".join(["/i/", "[i]", "1"] + ["0"] * 8)
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            src = Path(directory)/"wide.tsv"
            src.write_text(head + "\n" + line)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli(["solve", str(src)]), 0)
                self.assertEqual(cli(["oracle", str(src)]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
