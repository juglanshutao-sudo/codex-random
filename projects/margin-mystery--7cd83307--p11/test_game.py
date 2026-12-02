import io
import json
from contextlib import redirect_stderr, redirect_stdout
from itertools import combinations, permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from engine import Case, RuleError, bench
from marginalia import main as cli, read_case


def reference(q, world):
    projected = "".join(x for x in world if x in q.letters)
    a, b = q.letters[:2]
    if q.craft == "ink":
        return projected == q.letters
    if q.craft == "seam":
        return a+b in world or b+a in world
    return projected[1] == b


class Deduction(TestCase):
    def test_every_question_and_orientation(self):
        board = bench("binder")
        for craft in ("ink", "seam", "fold"):
            for ab in permutations(board.letters, 3 if craft == "fold" else 2):
                q = board.question(craft, "".join(ab))
                self.assertEqual(board.readings(board.mask(q)),
                                 [o for o in board.orders if reference(q, o)])

    def test_tree_covers_all_secrets_both_modes(self):
        for mode in ("binder", "apprentice"):
            case = Case("exhaust", mode)
            b = case.bench
            self.assertFalse(b.plan(b.all, b.budget-1)[0])
            depths = []
            for secret in b.orders:
                case = Case("exhaust", mode)
                case.secret = secret
                consistent = list(b.orders)
                while len(consistent) > 1:
                    ok, question = b.plan(case.worlds, case.left)
                    self.assertTrue(ok)
                    reply = case.ask(question)
                    consistent = [w for w in consistent if reference(question, w) == reply]
                    self.assertEqual(b.readings(case.worlds), consistent)
                depths.append(len(case.entries))
                case.bind(consistent[0])
                self.assertEqual(case.proof()["status"], "certified")
            self.assertEqual(max(depths), b.budget)

    def test_basis_cardinality_independently(self):
        case = Case("plum", "apprentice")
        for kind, letters in [("ink","AB"),("ink","BD"),("fold","ACD"),("seam","CD")]:
            try:
                case.ask(case.bench.question(kind, letters))
            except RuleError:
                continue
        case.bind(case.secret)
        report = case.proof()
        indices = [i-1 for i in report["minimum_entry_numbers"]]

        def same(part):
            return [p for p in case.bench.orders if all(reference(q,p) == yes
                    for i, (q, yes) in enumerate(case.entries) if i in part)] == case.bench.readings(case.worlds)

        self.assertTrue(same(indices))
        for k in range(len(indices)):
            self.assertFalse(any(same(part) for part in combinations(range(len(case.entries)), k)))

    def test_outcomes_and_closed_case(self):
        for guess, status in [("ADBC","unproven"),("ABCD","misbound")]:
            case = Case("plum","apprentice")
            self.assertEqual(case.proof(), {"status":"open","consistent_orders":24})
            case.bind(guess)
            report = case.proof()
            self.assertEqual((report["status"], report["minimum_entry_numbers"]), (status, []))
            self.assertNotEqual(report["alternative"], guess)
            with self.assertRaises(RuleError):
                case.ask(case.bench.question("ink","AB"))
        case = Case("plum","apprentice")
        q = case.bench.question("ink","AB")
        case.ask(q)
        with self.assertRaises(RuleError):
            case.ask(q)
        self.assertEqual(case.left, 4)
        case.bind("BADC")
        self.assertEqual(case.proof()["first_conflict"], 1)

    def test_all_ending_exhibits(self):
        from history.verify_exhibits import audit
        result = audit()
        self.assertEqual(result["unasked_separators_verified"], 288)
        self.assertEqual(result["filed_separators_verified"], 144)
        self.assertGreater(result["minimum_basis_omissions_verified"], 144)

    def test_spoofed_evidence(self):
        case = Case("plum","apprentice")
        case.ask(case.bench.question("ink","AB"))
        for wrong in [False, 1, "yes", None]:
            doc = case.record()
            doc["interviews"][0]["yes"] = wrong
            with self.assertRaises(RuleError):
                Case.restore(doc)
        for seed in ["","x"*65,"test\n","é",{},0]:
            with self.assertRaises(RuleError):
                Case(seed, "binder")

    def test_autosave_failure_open_and_sealed(self):
        for sealed in (False, True):
            with self.subTest(sealed=sealed), TemporaryDirectory() as tmp:
                save = Path(tmp) / "current.json"
                rescue = Path(tmp) / "rescued case.json"
                old = Path(tmp) / "previous.json"
                stream = io.StringIO()
                moves = iter(["seam AB", "ink AB", "fold ABC"] if sealed else [])

                def command(prompt):
                    question = next(moves, None)
                    if question:
                        return question
                    if not old.exists():
                        save.rename(old)
                        save.mkdir()
                        return "bind ADBC" if sealed else "ink AB"
                    if not rescue.exists():
                        return f"save {rescue}"
                    return "quit"

                with patch("builtins.input", side_effect=command), redirect_stdout(stream):
                    self.assertEqual(cli(["play", "--seed", "plum", "--save", str(save)]), 0)
                self.assertIn("Autosave failed", stream.getvalue())
                self.assertIsNone(read_case(old).binding)
                latest = read_case(rescue)
                self.assertEqual(len(latest.entries), 3 if sealed else 1)
                self.assertEqual(latest.proof()["status"], "certified" if sealed else "open")

    def test_cli_resume_and_readback(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            path = Path(tmp)/"my case.json"
            with patch("builtins.input", side_effect=["ink AA", f"save {path}","seam AB","quit"]):
                self.assertEqual(cli(["play","--seed","plum"]), 0)
            self.assertEqual(read_case(path).left, 4)
            with patch("builtins.input", side_effect=["ink AB","fold ABC","bind ADBC"]):
                self.assertEqual(cli(["resume", str(path)]),0)
            stream = io.StringIO()
            with redirect_stdout(stream):
                self.assertEqual(cli(["replay",str(path),"--json"]),0)
            self.assertEqual(json.loads(stream.getvalue())["status"],"certified")
            path.write_text("[]")
            self.assertEqual(cli(["replay",str(path)]),2)


if __name__ == "__main__":
    main()
