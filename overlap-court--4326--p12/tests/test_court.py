import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rewrite import Rule, check, peaks, read_rules, word_report
from v0_probe import oracle

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return read_rules(json.loads((ROOT / "fixtures" / f"{name}.json").read_text()))


def binary_words(n):
    return ["".join(w) for k in range(n + 1) for w in itertools.product("ab", repeat=k)]


class CriticalPairs(unittest.TestCase):
    def test_diamond_and_budget(self):
        r = fixture("diamond")
        for budget, expected in [(1, "unknown"), (2, "confluent")]:
            self.assertEqual(check(r, budget)["status"], expected)
        self.assertEqual([s[-1]["to"] for s in check(r, 2)["peaks"][0]["paths"]], ["x", "x"])

    def test_interior_both_orders(self):
        r = fixture("interior")
        for rules in [r, r[::-1]]:
            peak, = check(rules, 1)["peaks"]
            self.assertEqual(peak["kind"], "inclusion")
            self.assertEqual(set(peak["normal_forms"]), {"u", "ac"})
            self.assertEqual(peak["status"], "separated")

    def test_equal_lhs_and_identical_rules(self):
        r = [Rule("l", "a", ""), Rule("r", "a", "")]
        self.assertEqual(check(r, 1)["peaks"][0]["kind"], "coincident")
        self.assertEqual(check(r, 1)["status"], "confluent")
        r = [Rule("l", "aa", "a"), Rule("r", "aa", "b")]
        self.assertEqual(check(r, 1)["status"], "nonconfluent")

    def test_coco_self(self):
        p, = check(fixture("coco-self"), 1)["peaks"]
        self.assertEqual(p["source"], "fff")
        self.assertEqual(set(p["normal_forms"]), {"gf", "fg"})

    def test_repeated_inclusions(self):
        r = [Rule("x", "aa", "a"), Rule("y", "aaaa", "")]
        sites = [(p[2]["at"], p[3]["at"]) for p in peaks(r) if p[1] == "inclusion"]
        self.assertEqual(sorted(sites), [(0, 0), (1, 0), (2, 0)])

    def test_pair_can_join_and_have_distinct_normal_descendants(self):
        r = fixture("diamond") + [Rule("other", "pc", "y")]
        system = check(r, 10)
        self.assertEqual(system["status"], "nonconfluent")
        abc, = [p for p in system["peaks"] if p["source"] == "abc"]
        self.assertEqual((abc["status"], abc["common"]), ("joined", "x"))

    def test_witness_takes_precedence_over_unknown(self):
        r = fixture("diamond") + fixture("coco-self")
        report = check(r, 1)
        self.assertEqual({p["status"] for p in report["peaks"]}, {"unknown", "separated"})
        self.assertEqual(report["status"], "nonconfluent")

    def test_empty_and_unicode(self):
        self.assertEqual(check([], 1)["status"], "confluent")
        self.assertEqual(word_report("", [], 1)["forms"], [{"word": "", "path": []}])
        r = [Rule("消", "🌿", "")]
        self.assertEqual(word_report("纸🌿", r, 2)["forms"][0]["path"][0]["at"], 1)

    def test_word_and_its_budget(self):
        self.assertEqual(word_report("aAAa", fixture("free-cancel"), 10)["forms"][0]["word"], "")
        self.assertEqual(word_report("aAAa", fixture("free-cancel"), 1)["status"], "unknown")
        r = [Rule("l", "abcd", "x"), Rule("r", "abcd", "z"), Rule("t", "abcd", "y")]
        out = word_report("abcd", r, 3)
        self.assertFalse(out["complete"])
        self.assertEqual(out["status"], "multiple")

    def test_all_minimal_peaks_against_placed_redexes(self):
        r = [Rule("A", "a", ""), Rule("AA", "aa", "a"), Rule("ABA", "aba", "b"),
             Rule("BAA", "baa", "a"), Rule("ABA2", "aba", "")]
        observed = [(s, frozenset((m["rule"], m["at"]) for m in (l, t))) for s, _, l, t in peaks(r)]
        expected = set()
        for word in binary_words(5):
            sites = [(rule, k) for k in range(len(word)) for rule in r if word.startswith(rule.lhs, k)]
            for (u, x), (v, y) in itertools.combinations(sites, 2):
                if (min(x, y) == 0 and max(x + len(u.lhs), y + len(v.lhs)) == len(word)
                    and max(x,y) < min(x + len(u.lhs), y + len(v.lhs))):
                    expected.add((word, frozenset([(u.name, x), (v.name, y)])))
        self.assertEqual(set(observed), expected)
        self.assertEqual(len(observed), len(expected))

    def test_binary_systems_against_independent_word_oracle(self):
        # Every minimal overlap of two length-2 left sides has length <=3.
        options = [(w, b) for w in binary_words(2) if len(w) == 2 for b in ("", "a", "b")]
        for pairs in itertools.combinations(options, 2):
            r = [Rule(str(k), a, b) for k, (a, b) in enumerate(pairs)]
            forms = oracle(pairs)
            finite = all(len(forms(word)) == 1 for word in binary_words(3))
            self.assertEqual(check(r, 100)["status"], "confluent" if finite else "nonconfluent", pairs)

    def test_utf8_transport_and_scalar_values(self):
        cli = [sys.executable, "-B", "court.py"]
        for payload in [b'{"rules":[{"id":"a","lhs":"aa","rhs":"' + bytes([255]) + b'"}]}',
                        br'{"rules":[{"id":"a","lhs":"aa","rhs":"\udfff"}]}',
                        br'{"rules":[{"id":"\ud800","lhs":"aa","rhs":"a"}]}']:
            process = subprocess.run(cli + ["check", "-", "--json"], cwd=ROOT, input=payload, capture_output=True)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stdout, b"")
            self.assertIn("输入错误", process.stderr.decode("utf-8"))
        if sys.platform != "win32":
            process = subprocess.run(cli + ["word", "fixtures/diamond.json", bytes([255]), "--json"],
                                     cwd=ROOT, capture_output=True)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stdout, b"")
            self.assertIn("输入错误", process.stderr.decode("utf-8"))

    def test_cli_contract(self):
        def run(*opts, stdin=None):
            return subprocess.run([sys.executable, "-B", "court.py", *opts], cwd=ROOT,
                                  input=stdin, text=True, capture_output=True)
        for args, code, verdict in [
            (["check", "fixtures/diamond.json"], 0, "confluent"),
            (["check", "fixtures/diamond.json", "--limit", "1"], 3, "unknown"),
            (["check", "fixtures/interior.json"], 1, "nonconfluent"),
            (["word", "fixtures/free-cancel.json", ""], 0, "unique")]:
            proc = run(*args, "--json")
            self.assertEqual(proc.returncode, code)
            self.assertEqual(json.loads(proc.stdout)["status"], verdict)
        for wrong in [
            {"rules":[{"id":"grow","lhs":"a","rhs":"aa"}]},
            {"rules":[{"id":"eq","lhs":"b","rhs":"a"}]},
            {"rules":[{"id":"empty","lhs":"","rhs":""}]},
            {"rules":[{"id":"r","lhs":"a","rhs":""}]*2},
            {"rules":[{"id":"r","lhs":1,"rhs":""}]}, {"rules":[],"rulez":[]}, None]:
            self.assertEqual(run("check", "-", stdin=json.dumps(wrong)).returncode, 2)
        for raw in ["{", '{"rules":[],"rules":[]}']:
            self.assertEqual(run("check", "-", stdin=raw).returncode, 2)
        self.assertEqual(run("check", "-", "--limit", "0", stdin='{"rules":[]}').returncode, 2)
        self.assertEqual(run("check", "missing-file").returncode, 2)


if __name__ == "__main__":
    unittest.main()
