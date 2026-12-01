import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evidence.probe import legal_tenths
from tenpin import LedgerError, add, next_rack, notation, parse_frame, replacement, rows

BASE = Path(__file__).resolve().parents[1]
CARD = "8- 5/ 35 81 71 X 9/ X X 8/6".split()


class Rules(unittest.TestCase):
    def test_usbc_full_card(self):
        self.assertEqual([r[3] for r in rows(add([], CARD))],
                         [8, 21, 29, 38, 46, 66, 86, 114, 134, 150])

    def test_usbc_pauses(self):
        before = add([], CARD[:9])
        self.assertEqual([r[3] for r in rows(before)][-3:], [86, None, None])
        after = list(rows(add(before, ["8"])))
        self.assertEqual(after[7][3:], (114, "结清", "9.1=10 10.1=8"))
        self.assertEqual(after[8][3:], (None, "待 1 球红利", "10.1=8"))
        self.assertEqual(after[9][4], "待投第2球")
        self.assertEqual(list(rows(add(before, ["8/"])))[8][3], 134)

    def test_extremes(self):
        for words, expected in [(["X"] * 12, 300), (["0"] * 20, 0),
                                (["5/"] * 10 + ["5"], 150), (["9-"] * 10, 90)]:
            self.assertEqual(list(rows(add([], words)))[-1][3], expected)

    def test_final_frame_exhaustive(self):
        oracle = set(legal_tenths())
        accepted = set()
        for size in (2, 3):
            for outcome in itertools.product(range(11), repeat=size):
                try:
                    frame = parse_frame(10, list(map(str, outcome)))
                except LedgerError:
                    continue
                if next_rack(10, frame) is None:
                    accepted.add(outcome)
        self.assertEqual(accepted, oracle)

    def test_rack_identity_on_zero(self):
        for balls, expected in [([0, 10], "-/"), ([10, 0, 10], "X-/"),
                                ([0, 10, 10], "-/X"), ([10, 10, 0], "XX-")]:
            self.assertEqual(notation(10, balls), expected)
        for n, words in [(1, ["-X"]), (10, ["X-X"]), (10, ["X/"]), (1, ["/"])]:
            with self.assertRaises(LedgerError):
                parse_frame(n, words)

    def test_change_frame_length_preserves_later_slots(self):
        frames = add([], ["X", "9/", "72"])
        corrected = replacement(frames, 1, ["81"])
        self.assertEqual(corrected, [[8, 1], [9, 1], [7, 2]])
        self.assertEqual(list(rows(corrected))[-1][3], 35)
        with self.assertRaises(LedgerError):
            replacement(frames, 1, ["8"])


class Commands(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = Path(self.temp.name) / "分数.json"

    def run_cli(self, cmd, *args, ok=True):
        run = subprocess.run([sys.executable, str(BASE / "ledger.py"), cmd,
                              str(self.file), *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if ok else 2, run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        return run.stdout if ok else run.stderr

    def test_lifecycle_and_failed_batch(self):
        self.run_cli("new")
        self.run_cli("roll", *CARD)
        self.assertIn("完赛 · 150 分", self.run_cli("show"))
        old = self.file.read_bytes()
        for cmd, args in [("new", []), ("roll", ["0"]), ("fix", ["3", "95"])]:
            self.run_cli(cmd, *args, ok=False)
            self.assertEqual(old, self.file.read_bytes())
        self.run_cli("fix", "3", "45")
        self.assertIn("完赛 · 152 分", self.run_cli("show"))
        self.assertIn("10\t8/6\t16\t152", self.run_cli("export"))
        self.assertIn('"op": "fix"', self.run_cli("history"))

    def test_missing_and_invalid_record(self):
        self.run_cli("show", ok=False)
        for content in ["{", "[]", '{"format": "other", "events":[]}',
                        json.dumps({"format": "tenpin-ledger/1", "events": [
                            {"op": "roll", "balls": [True]}]})]:
            self.file.write_text(content)
            self.run_cli("show", ok=False)
            self.assertEqual(content, self.file.read_text())

    def test_invalid_append_transaction(self):
        self.run_cli("new")
        old = self.file.read_bytes()
        self.run_cli("roll", "8/", "X", "98", ok=False)
        self.assertEqual(self.file.read_bytes(), old)

    def test_concurrent_appends(self):
        self.run_cli("new")
        children = [subprocess.Popen([sys.executable, str(BASE / "ledger.py"),
                                     "roll", str(self.file), "0"],
                                    stdout=subprocess.DEVNULL) for _ in range(10)]
        self.assertEqual([child.wait() for child in children], [0] * 10)
        self.assertEqual(len(json.loads(self.file.read_text())["events"]), 10)
        self.assertIn("第 6 格第 1 球", self.run_cli("show"))

    def test_history_snapshots_and_invalid_suffix(self):
        self.run_cli("new")
        self.run_cli("roll", "X", "X", "8/", "54")
        self.run_cli("fix", "3", "72")
        old = self.file.read_bytes()
        self.assertIn("第 1 格第 1 球", self.run_cli("show", "--at", "0"))
        self.assertIn("回看 · 事件 1 / 2", self.run_cli("show", "--at", "1"))
        def totals(at):
            output = self.run_cli("export", "--at", str(at))
            return [int(line.split("\t")[3]) for line in output.splitlines()[1:]]
        self.assertEqual(totals(1), [28, 48, 63, 72])
        self.assertEqual(totals(2), [27, 46, 55, 64])
        self.assertEqual(self.run_cli("export", "--at", "2"), self.run_cli("export"))
        for wrong in ("3", "-1", "one"):
            self.run_cli("show", "--at", wrong, ok=False)
        self.assertEqual(old, self.file.read_bytes())
        record = json.loads(old)
        record["events"].append({"op": "roll", "balls": [12]})
        self.file.write_text(json.dumps(record))
        self.assertIn("事件 3 无效", self.run_cli("show", "--at", "1", ok=False))

    def test_preview_shifted_sources_and_commit(self):
        self.run_cli("new")
        self.run_cli("roll", *(["X"] * 12))
        original = self.file.read_bytes()
        preview = self.run_cli("preview", "9", "8/")
        self.assertIn("基于事件 1", preview)
        self.assertIn("8.1=10 9.1=10 → 8.1=10 9.1=8", preview)
        self.assertIn("9.1=10 10.1=10 → 9.1=8 9.2=2", preview)
        self.assertIn("10.1=10 10.2=10 → 10.1=10", preview)
        self.assertIn("终局  300 分 → 278 分（-22）", preview)
        self.run_cli("preview", "9", "99", ok=False)
        self.assertEqual(self.file.read_bytes(), original)
        self.run_cli("fix", "9", "8/", "--if-event", "1")
        self.assertIn("完赛 · 278 分", self.run_cli("show"))
        self.assertIn("完赛 · 300 分", self.run_cli("show", "--at", "1"))
        self.assertIn("278 分 → 未完赛", self.run_cli("preview", "10", "X-"))

    def test_concurrent_corrections_to_previewed_event(self):
        self.run_cli("new")
        self.run_cli("roll", *(["X"] * 12))
        self.run_cli("preview", "9", "8/")
        self.run_cli("preview", "9", "7/")
        jobs = [subprocess.Popen([sys.executable, str(BASE / "ledger.py"), "fix",
                                  str(self.file), "9", marks, "--if-event", "1"],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                for marks in ("8/", "7/")]
        messages = [job.communicate() for job in jobs]
        self.assertEqual(sorted(job.returncode for job in jobs), [0, 2])
        self.assertTrue(any("预期事件 1，实际为 2" in stderr for _, stderr in messages))
        self.assertEqual(len(json.loads(self.file.read_text())["events"]), 2)
        self.assertEqual(self.run_cli("show", "--at", "1").splitlines()[-1], "完赛 · 300 分")
