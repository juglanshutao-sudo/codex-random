from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from files import read_problem
from invariants import find_obstruction, separating_weights
from kernel import prove, replay
from search import Search
from syntax import LedgerError, Parser

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return read_problem(ROOT / "examples" / (name + ".once"))


class InvariantTests(unittest.TestCase):
    def test_exchange_and_fractional_ratio(self):
        for name, weights, stock, goal in [
            ("exchange_short", {"Blue": 1, "Green": 1}, 1, 2),
            ("exchange_ratio", {"Blue": 3, "Green": 2}, 6, 4),
            ("unknown", {"Ink": 1, "Mark": 1}, 0, 1),
        ]:
            with self.subTest(name=name):
                p = example(name)
                status, cert = Search(p, 0, 1).run()
                self.assertEqual(status, "REFUTED")
                self.assertEqual((cert["weights"], cert["stock_weight"], cert["goal_weight"]),
                                 (weights, stock, goal))
                replay(p, cert)

    def test_repeated_rows_signed_vector_and_second_free_coordinate(self):
        p = Parser("keep pair_supply:A*B; keep another:B*A; goal A;").problem()
        cert = find_obstruction(p)
        self.assertEqual(cert["weights"], {"A": 1, "B": -1})
        self.assertEqual(cert["persistent_weights"], {"another": 0, "pair_supply": 0})
        replay(p, cert)
        p = Parser("rule ab:A-o B; rule cd:C-o D; linear x:A*C; goal B*D*D;").problem()
        self.assertEqual(find_obstruction(p)["weights"], {"C": 1, "D": 1})

    def test_exact_fraction_arithmetic(self):
        p = 2 ** 59 + 1
        q = 2 ** 59 - 1
        self.assertEqual(separating_weights([{"A": -p, "B": q}], {"A": 1}), {"A": q, "B": p})

    def test_provable_direction_and_parity(self):
        p = example("exchange_exact")
        self.assertIsNone(find_obstruction(p))
        status, proof = Search(p, 7, 18000).run()
        self.assertEqual(status, "PROVED")
        replay(p, prove(p, proof))
        for name in ("exchange_reverse", "exchange_parity"):
            p = example(name)
            self.assertIsNone(find_obstruction(p))
            self.assertEqual(Search(p, 2, 200).run()[0], "UNKNOWN")

    def test_malformed_and_forged_claims(self):
        p = example("exchange_short")
        cert = find_obstruction(p)
        for field, value in [
            ("weights", []), ("weights", {}), ("weights", {"Blue": True, "Green": 1}),
            ("weights", {"Blue": 1, "Green": 1.0}), ("weights", {"Blue": 1, "Green": 0}),
            ("weights", {"Blue": 1, "Green": 2}), ("weights", {"Blue": 1, "Green": 1, "Ghost": 7}),
            ("persistent_weights", {"exchange": 1}), ("linear_weights", {}),
            ("stock_weight", 3), ("goal_weight", False),
        ]:
            with self.subTest(field=field, value=value), self.assertRaises(LedgerError):
                replay(p, cert | {field: value})
        # 另一组有效整数也能独立验真，不要求复制求解器所选的基或符号。
        alt = deepcopy(cert)
        alt.update(weights={"Blue": -2, "Green": -2}, linear_weights={"ticket": -2},
                   stock_weight=-2, goal_weight=-4)
        replay(p, alt)
        # 可重复获得蓝券会破坏两种票合计的守恒，主动改指纹仍应拒绝。
        altered = Parser("rule exchange:Blue-o Green; keep issue:Blue; linear ticket:Blue; goal Green*Green;").problem()
        forged = cert | {"statement": altered.digest(), "persistent_weights": {"exchange": 0, "issue": 0}}
        with self.assertRaises(LedgerError):
            replay(altered, forged)

    def test_independent_cli_replays_new_and_historical_fixtures(self):
        # 临时目录刻意只有核验器、内核、格式及文件 I/O，缺少求解器和有理消元模块。
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in ("verify.py", "kernel.py", "syntax.py", "files.py"):
                (path / name).write_bytes((ROOT / name).read_bytes())
            for source, evidence in [("counter", "counter"), ("refuted", "refuted"),
                                     ("exchange_ratio", "exchange-ratio"), ("exchange_short", "exchange-short")]:
                result = subprocess.run([sys.executable, "-I", "-c",
                    "import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('verify.py',run_name='__main__')",
                    ROOT / "examples" / (source + ".once"), ROOT / "evidence" / (evidence + ".json")],
                    cwd=path, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("VERIFIED", result.stdout)
            cert = json.loads((ROOT / "evidence/exchange-ratio.json").read_text())
            cert["weights"]["Blue"] = 4
            forged = path / "forged.json"
            forged.write_text(json.dumps(cert))
            result = subprocess.run([sys.executable, "verify.py", ROOT / "examples/exchange_ratio.once", forged],
                                    cwd=path, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("REJECTED", result.stderr)
