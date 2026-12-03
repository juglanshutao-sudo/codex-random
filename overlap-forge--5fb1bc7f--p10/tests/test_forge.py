import copy
import itertools
import random
import unittest
from pathlib import Path

from checker import critical_words, verify
from completion import complete, overlaps
from spec import read_json

HERE = Path(__file__).resolve().parents[1]


def example(name):
    return read_json(HERE / "examples" / (name + ".json"))


def binary(n):
    return ["".join(cs) for k in range(n+1) for cs in itertools.product("ab", repeat=k)]


def redexes(w, rules):
    return [(i+1, k) for i, (lhs, _) in enumerate(rules)
            for k in range(len(w)) if w.startswith(lhs, k)]


def brute_peaks(rules):
    peaks = set()
    for w in binary(2 * max(len(a) for a, _ in rules) - 1):
        for (i, k), (j, l) in itertools.combinations(redexes(w, rules), 2):
            ei, ej = k + len(rules[i-1][0]), l + len(rules[j-1][0])
            if min(k, l) == 0 and max(ei, ej) == len(w) and max(k, l) < min(ei, ej):
                peaks.add((w, i, k, j, l))
    return peaks


def packed(peaks):
    return [(p["word"], *p["arms"][0], *p["arms"][1]) for p in peaks]


def normal_forms(w, rules):
    pending, seen, ends = [w], set(), set()
    while pending:
        s = pending.pop()
        if s in seen:
            continue
        seen.add(s)
        arms = redexes(s, rules)
        if not arms:
            ends.add(s)
        for n, k in arms:
            a, b = rules[n-1]
            pending.append(s[:k] + b + s[k+len(a):])
    return ends


class ForgeTests(unittest.TestCase):
    def test_chain_with_new_left_sides_and_equal_length(self):
        rep = complete(example("chain"))
        self.assertEqual(verify(rep)["final_closed_peaks"], len(rep["rounds"][-1]["visits"]))
        self.assertEqual([(r["lhs"],r["rhs"]) for r in rep["rules"][2:]],
                         [("bb","a"),("aba","b"),("ba","ab")])
        self.assertIn(3, [a[0] for a in rep["rounds"][1]["visits"][-1]["arms"]])
        self.assertEqual(rep["used"], {"new_rules":3, "peaks":24, "steps":23})

    def test_independent_algebraic_baseline(self):
        # abb=epsilon and aa=epsilon present cyclic order 4 with a=b^2.
        rules = [(r["lhs"], r["rhs"]) for r in complete(example("chain"))["rules"]]
        spellings = ["", "b", "a", "ab"]
        for w in binary(8):
            self.assertEqual(normal_forms(w, rules), {spellings[(2*w.count("a")+w.count("b")) % 4]})

    def test_all_minimal_hosts_for_short_binary_lhs(self):
        for a,b in itertools.combinations_with_replacement(binary(3)[1:], 2):
            rules = [(a,""),(b,"a")]
            gold = brute_peaks(rules)
            for generator in (overlaps, critical_words):
                emitted = packed(generator(rules))
                self.assertCountEqual(emitted, gold, (a,b))

    def test_alphabet_precedence_and_unicode(self):
        rep = complete(example("shortlex"))
        verify(rep)
        self.assertEqual((rep["rules"][0]["lhs"],rep["rules"][0]["rhs"]), ("az","za"))
        inp = dict(alphabet=["水","火"], equations=[["水火","火水"]], words=["火水火水"])
        r = complete(inp)
        verify(r)
        self.assertEqual(r["queries"][0]["end"], "水水火火")

    def test_boundaries(self):
        for key in ("new_rules", "peaks", "steps", "rule_length"):
            raw = example("chain")
            raw["limits"][key] = 0
            rep = complete(raw)
            self.assertEqual(verify(rep)["reason"], key)
            self.assertTrue(all(q["status"] == "irreducible" for q in rep["queries"]))
        no = complete(dict(alphabet=["a"], equations=[["a","a"]], words=["","aa"], limits={"peaks":0}))
        self.assertEqual(verify(no)["final_closed_peaks"], 0)
        dup = complete(dict(alphabet=["a"], equations=[["","a"],["a",""],["a","a"]]))
        self.assertEqual(len(dup["rules"]), 1)
        verify(dup)
        inp = example("chain")
        inp["limits"]["query_steps"] = 0
        rep = complete(inp)
        verify(rep)
        self.assertEqual([q["status"] for q in rep["queries"]], ["paused","paused","canonical","paused"])

    def test_random_closure_and_all_branch_schedules(self):
        rng = random.Random(41010)
        choices = binary(3)
        closed = 0
        for _ in range(60):
            eqs = [rng.sample(choices, 2) for _ in range(2)]
            rep = complete(dict(alphabet=["a","b"], equations=eqs, limits={"new_rules":5,"peaks":200}))
            verify(rep)
            if rep["status"] == "closed":
                closed += 1
                rules = [(r["lhs"], r["rhs"]) for r in rep["rules"]]
                for w in binary(4):
                    self.assertEqual(len(normal_forms(w,rules)), 1)
        self.assertGreaterEqual(closed, 40)

    def test_tamper(self):
        base = complete(example("chain"))
        def fake(r):
            r["rules"][2]["rhs"] = "bb"
        def omitted(r):
            r["rounds"][-1]["visits"].pop()
        def arm(r):
            r["rounds"][1]["visits"][-1]["arms"][0][1] += 1
        def tail(r):
            traces = [t for rr in r["rounds"] for v in rr["visits"] for t in v["traces"] if t]
            traces[0][0][0] = True
        def false_closed(r):
            r["rounds"].pop()
        def query(r):
            r["queries"][0]["end"] = "xx"
        for change in (fake, omitted, arm, tail, false_closed, query):
            r = copy.deepcopy(base)
            change(r)
            with self.assertRaises(ValueError, msg=change.__name__):
                verify(r)
        with self.assertRaises(ValueError):
            verify(base, example("shortlex"))
        r = complete(example("budget"))
        r["status"] = "closed"
        with self.assertRaises(ValueError):
            verify(r)

    def test_bad_inputs(self):
        for raw in (dict(alphabet=["a","a"],equations=[]), dict(alphabet=["a"],equations=[["a","b"]]),
                    dict(alphabet=["a"],equations=[],limits={"steps":True}),
                    dict(alphabet=["a"],equations=[],word=["a"])):
            with self.assertRaises(ValueError):
                complete(raw)


if __name__ == "__main__":
    unittest.main()
