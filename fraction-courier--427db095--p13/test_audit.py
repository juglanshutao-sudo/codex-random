"""Cross-check symbolic thresholds with actual arithmetic and the source interpreter."""
from fractions import Fraction
from pathlib import Path
import random
import unittest

import audit
import counter
import machine
from test_courier import SOURCE, TABLE, invoke


def brute(code, sym, table, limit):
    """No guard factoring: multiply the starting integer by each candidate fraction."""
    for phase, markers in (("source", sym["labels"]), ("jump", sym["jump_to"])):
        for label, control in markers.items():
            for a in range(limit + 1):
                for b in range(limit + 1):
                    n = control * 2**a * 3**b
                    if phase == "jump":
                        want = sym["labels"][label] * 2**a * 3**b
                    else:
                        nxt = counter.step(code, (label, a, b))
                        want = None
                        if nxt is not None:
                            dst, x, y = nxt
                            want = sym["jump_to"][dst] * 2**x * 3**y
                    observed = next((int(f) for p, q in table
                                     if (f := Fraction(n*p, q)).denominator == 1), None)
                    if observed != want:
                        return False
    return True


class AuditTests(unittest.TestCase):
    def test_complete_transfer(self):
        code, trace = invoke("audit", SOURCE, TABLE)
        self.assertEqual((code, trace[-1]),
                         (0, {"event":"verified", "control_phases":6, "threshold_cells":7}))

    def test_unreachable_high_threshold_vs_replay(self):
        src, mutant = "examples/dormant.ctr", "examples/dormant-mutated.frac"
        self.assertEqual(invoke("compare", src, mutant)[0], 0)
        result, trace = invoke("audit", src, mutant)
        self.assertEqual(result, 1)
        witness = trace[-1]
        self.assertEqual((witness["label"], witness["A"], witness["B"]), ("dormant", 5, 2))
        good = invoke("raw", "examples/dormant.frac", str(witness["integer"]), "--micro", "1")[1][1]
        bad = invoke("raw", mutant, str(witness["integer"]), "--micro", "1")[1][1]
        self.assertEqual((good["after"], bad["after"], bad["rule"]),
                         (witness["expected"], witness["actual"], witness["rule"]))

    def test_intermediate_only_fault(self):
        code = counter.parse(Path(SOURCE).read_text())
        sym = counter.symbols(code)
        original = machine.load(Path(TABLE).read_text())
        temp = sym["jump_to"]["give"]
        bad = [(1, temp * 3**3)] + original
        last = list(audit.check(code, sym, bad))[-1]
        self.assertEqual((last["phase"], last["label"], last["B"]), ("jump","give",3))

    def test_equivalent_shadowed_row(self):
        code = counter.parse(Path(SOURCE).read_text())
        table = machine.load(Path(TABLE).read_text())
        table.append((1,10))  # Always shadowed by positive-take rule.
        self.assertEqual(list(audit.check(code, counter.symbols(code), table))[-1]["event"], "verified")

    def test_threshold_verdict_against_small_exhaustion(self):
        samples = ["x: DEC B x y\ny: INC A x", "x: INC B y\ny: DEC A x end\nend: HALT"]
        rng = random.Random(685)
        for src in samples:
            code = counter.parse(src)
            sym = counter.symbols(code)
            good = machine.load(counter.compile_text(code, sym))
            markers = [1, 277, *sym["labels"].values(), *sym["jump_to"].values()]
            for case in range(40):
                table = list(good)
                p = rng.randrange(1, 20)
                q = rng.choice(markers) * 2**rng.randrange(5) * 3**rng.randrange(5)
                f = Fraction(p, q)
                table.insert(rng.randrange(len(table) + 1), (f.numerator, f.denominator))
                verdict = list(audit.check(code, sym, table))[-1]["event"]
                with self.subTest(src=src, case=case):
                    # Every inserted threshold lies in [0,4], so enumeration is sufficient here.
                    self.assertEqual(verdict == "verified", brute(code, sym, table, 4))
