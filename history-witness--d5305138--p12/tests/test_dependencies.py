"""V3 known-answer and independent graph/subhistory validation."""
import copy
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from history_witness.history import read_history, parse_records, canonical, HistoryError
from history_witness.search import check, Limits
from history_witness.reduce import minimize, verify_reduction
from history_witness.dependencies import DependencyGraph
from oracle import oracle
from test_v0 import history

ROOT = Path(__file__).resolve().parents[1]


def document(h, requires):
    return {"format": "history-witness-dependencies/v1", "history_sha256": h.digest, "requires": requires}


def raw_closed(ids, pairs):
    return all(b not in ids or a in ids for b, a in pairs)


def raw_removal(root, retained, pairs):
    # Independent truth-table definition: largest allowed retained subset after
    # deleting root. No traversal or production graph helpers are used.
    choices = []
    others = sorted(set(retained) - {root})
    for bits in product((False, True), repeat=len(others)):
        candidate = {oid for oid, include in zip(others, bits) if include}
        if raw_closed(candidate, pairs):
            choices.append(candidate)
    largest = set().union(*choices) if choices else set()
    assert raw_closed(largest, pairs)
    return set(retained) - largest


class DependencyReduction(unittest.TestCase):
    def test_captured_set_before_after(self):
        h = read_history(ROOT / "artifacts/demo/set-racy.jsonl")
        adds = [op.id for op in h.operations if op.name == "add"]
        observed = next(op.id for op in h.operations if op.name == "snapshot")
        formal, small = minimize(h)
        declared = document(h, {observed: adds})
        report, closed = minimize(h, dependencies=declared)
        self.assertEqual([observed], [op.id for op in small.operations])
        self.assertEqual("one_minimal", formal["minimality"])
        self.assertEqual("dependency_closed_one_minimal", report["minimality"])
        self.assertEqual("declared_dependencies", report["mode"])
        self.assertEqual(h.digest, closed.digest)
        self.assertEqual(3, len(closed.operations))
        verified = verify_reduction(h, closed, report, dependencies=declared)
        self.assertTrue(verified["valid"])
        self.assertEqual(3, len(report["final_trials"]))

    def test_validation_rejects_bad_declarations(self):
        h = read_history(ROOT / "examples/double-cas.jsonl")
        bad = [document(h, {"absent": []}), document(h, {"cas-a": ["absent"]}),
               document(h, {"cas-a": ["cas-a"]}), document(h, {"cas-a": ["cas-b", "cas-b"]}),
               document(h, {"cas-a": "cas-b"}), document(h, {"cas-a": [1]}),
               document(h, [])]
        wrong = document(h, {}); wrong["history_sha256"] = "0" * 64; bad.append(wrong)
        wrong = document(h, {}); wrong["unexpected"] = 1; bad.append(wrong)
        for declaration in bad:
            with self.subTest(declaration=declaration), self.assertRaises(HistoryError):
                DependencyGraph(h, declaration)

    def test_transitive_diamond_and_cycle(self):
        h = history("cas-register", 0, [(str(i), i, 10+i, "read", {}, 0) for i in range(5)])
        g = DependencyGraph(h, document(h, {"1": ["0"], "2": ["0"], "3": ["1", "2"], "4": ["3"]}))
        self.assertEqual(set("01234"), g.removal("0", set("01234")))
        self.assertEqual(set("134"), g.removal("1", set("01234")))
        g = DependencyGraph(h, document(h, {"0": ["1"], "1": ["0"], "2": ["1"], "3": ["2"]}))
        self.assertEqual(set("0123"), g.removal("0", set("01234")))
        self.assertEqual(set("4"), g.removal("4", set("01234")))
        with self.assertRaises(HistoryError):
            g.require_closed({"2"})

    def test_empty_declaration_preserves_formal_result_with_distinct_claim(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        formal, reduced = minimize(h)
        report, same = minimize(h, dependencies=document(h, {}))
        self.assertEqual(reduced.digest, same.digest)
        self.assertEqual("one_minimal", formal["minimality"])
        self.assertEqual("dependency_closed_one_minimal", report["minimality"])

    def test_budget_unknown_and_final_check_exact_cap(self):
        h = read_history(ROOT / "examples/double-cas.jsonl")
        deps = document(h, {"cas-a": ["cas-b"], "cas-b": ["cas-a"]})
        incomplete, same = minimize(h, max_checks=1, dependencies=deps)
        self.assertEqual("incomplete", incomplete["minimality"])
        self.assertEqual(h.digest, same.digest)
        exact, _ = minimize(h, max_checks=2, dependencies=deps)
        self.assertEqual("dependency_closed_one_minimal", exact["minimality"])
        self.assertEqual(2, exact["checks"])
        unknown, _ = minimize(h, limits=Limits(states=0), dependencies=deps)
        self.assertEqual(("unknown", "not_attempted"), (unknown["status"], unknown["minimality"]))
        time_unknown, _ = minimize(h, limits=Limits(seconds=0), dependencies=deps)
        self.assertEqual("unknown", time_unknown["status"])
        total_unknown, _ = minimize(h, total_seconds=1e-12, dependencies=deps)
        self.assertEqual(("unknown", "not_attempted"), (total_unknown["status"], total_unknown["minimality"]))
        audit = verify_reduction(h, h, exact, limits=Limits(states=0), dependencies=deps)
        self.assertEqual("unknown", audit["status"])
        self.assertIsNone(audit["valid"])

    def test_persist_reopen_repeat_and_real_time(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        deps = document(h, {"snapshot": ["add-a", "add-b"]})
        report, reduced = minimize(h, dependencies=deps)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"reduced.jsonl"
            reduced.write(path)
            reopened = read_history(path)
            report2, repeated = minimize(reopened, dependencies=report["projected_dependencies"])
            self.assertEqual(reduced.digest, repeated.digest)
            self.assertEqual(report["minimality"], report2["minimality"])
            self.assertEqual(list(reduced.records), [r for r in h.records if r["type"] == "meta" or r["id"] in report["retained_ids"]])
            old = {op.id:op for op in h.operations}
            for a in reduced.operations:
                for b in reduced.operations:
                    if old[a.id].end is not None and old[a.id].end < old[b.id].call:
                        self.assertLess(a.end, b.call)
            self.assertEqual(canonical(h.meta["initial"]), canonical(reduced.meta["initial"]))

    def test_verification_rejects_false_claim_and_tampering(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        deps = document(h, {"snapshot": ["add-a", "add-b"]})
        report, reduced = minimize(h, dependencies=deps)
        changes = []
        r = copy.deepcopy(report); r["retained_ids"] = ["snapshot"]; changes.append(r)
        r = copy.deepcopy(report); r["dependencies"]["requires"] = {}; changes.append(r)
        r = copy.deepcopy(report); r["final_trials"][0]["candidate_sha256"] = "0"*64; changes.append(r)
        r = copy.deepcopy(report); r["mode"] = "formal"; changes.append(r)
        for r in changes:
            with self.assertRaises(HistoryError):
                verify_reduction(h, reduced, r, dependencies=deps)
        r = copy.deepcopy(report)
        r["minimality"] = "one_minimal"
        with self.assertRaises(HistoryError):
            verify_reduction(h, reduced, r)

    def test_verifier_reexecutes_well_formed_but_false_minimality_claim(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        report, unchanged = minimize(h, max_checks=1)
        self.assertEqual(h.digest, unchanged.digest)
        report["minimality"] = "one_minimal"
        report["final_trials"] = []
        for op in h.operations:
            candidate = h.subset(o.id for o in h.operations if o.id != op.id)
            report["final_trials"].append({"roots": [op.id], "removed_ids": [op.id],
                "candidate_sha256": candidate.digest, "candidate_operations": len(candidate.operations),
                "status": "linearizable", "reason": "witness_found"})
        # The report has valid syntax, IDs and hashes, but its claimed verdicts
        # are false. Verification must actually run the candidate check.
        with self.assertRaisesRegex(HistoryError, "minimality is false"):
            verify_reduction(h, unchanged, report)

    def test_exhaustive_three_node_graphs_and_closed_subsets(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        ids = [op.id for op in h.operations]
        edges = [(b, a) for b in ids for a in ids if b != a]
        statuses = {}
        for bits in product((False, True), repeat=len(ids)):
            subset = frozenset(oid for oid, include in zip(ids, bits) if include)
            statuses[subset] = oracle(h.subset(subset).records)
        for bits in product((False, True), repeat=len(edges)):
            pairs = [edge for edge, include in zip(edges, bits) if include]
            requires = {oid: [a for b, a in pairs if b == oid] for oid in ids}
            graph = DependencyGraph(h, document(h, requires))
            for retained in statuses:
                if not raw_closed(retained, pairs):
                    continue
                for root in retained:
                    self.assertEqual(raw_removal(root, retained, pairs), graph.removal(root, retained))
            report, reduced = minimize(h, dependencies=document(h, requires))
            remaining = {op.id for op in reduced.operations}
            self.assertTrue(raw_closed(remaining, pairs))
            self.assertFalse(statuses[frozenset(remaining)])
            self.assertEqual("dependency_closed_one_minimal", report["minimality"])
            for root in remaining:
                removal = raw_removal(root, remaining, pairs)
                self.assertTrue(statuses[frozenset(remaining - removal)])


class DependencyCLI(unittest.TestCase):
    def run_cli(self, *args, expected=0):
        r = subprocess.run([sys.executable, "-B", "-m", "history_witness", *map(str,args)],
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        self.assertEqual(expected, r.returncode, (r.stdout,r.stderr))
        return json.loads(r.stdout or r.stderr)

    def test_cli_complete_roundtrip_and_errors(self):
        h = read_history(ROOT / "examples/set-lost-update.jsonl")
        deps = document(h, {"snapshot": ["add-a", "add-b"]})
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            depfile, reduced, report, projected = [d/name for name in ("deps.json","reduced.jsonl","report.json","projected.json")]
            depfile.write_text(json.dumps(deps))
            result = self.run_cli("minimize", "examples/set-lost-update.jsonl", "--dependencies", depfile,
                    "--output", reduced, "--report", report, "--output-dependencies", projected)
            self.assertEqual("dependency_closed_one_minimal", result["minimality"])
            verified = self.run_cli("verify-reduction", "examples/set-lost-update.jsonl", reduced, report,
                                    "--dependencies", depfile)
            self.assertTrue(verified["valid"])
            self.run_cli("verify-reduction", "examples/set-lost-update.jsonl", reduced, report,
                         "--max-checks", "1", expected=2)
            self.run_cli("minimize", reduced, "--dependencies", projected,
                         "--output", d/"again.jsonl", "--report", d/"again.json")
            self.assertEqual(read_history(reduced).digest, read_history(d/"again.jsonl").digest)
            depfile.write_text('{"format":"history-witness-dependencies/v1","format":"bad"}')
            self.run_cli("minimize", "examples/set-lost-update.jsonl", "--dependencies", depfile,
                         "--output", reduced, "--report", report, expected=3)
            self.run_cli("minimize", "examples/set-lost-update.jsonl", "--output", reduced,
                         "--report", report, "--output-dependencies", projected, expected=3)
            depfile.write_text(json.dumps(deps))
            self.run_cli("minimize", "examples/set-lost-update.jsonl", "--dependencies", depfile,
                         "--output", reduced, "--report", report, "--output-dependencies", projected,
                         "--max-states", "0", expected=2)
            self.assertEqual("history-witness-no-reduced-history/v1", json.loads(reduced.read_text())["format"])
            self.assertEqual("history-witness-no-dependencies/v1", json.loads(projected.read_text())["format"])


if __name__ == "__main__":
    unittest.main()
