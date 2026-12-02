"""Independent finite truth-table closure oracle plus existing permutation oracle.

All 64 directed graphs on three operation IDs (cycles included). The expected
removal is computed by enumerating *all allowed retained subsets*, not graph walks.
"""
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from oracle import oracle
from history_witness.history import read_history
from history_witness.dependencies import DependencyGraph
from history_witness.reduce import minimize, verify_reduction
from history_witness.io import write_json


def closed(ids, pairs):
    return all(b not in ids or a in ids for b, a in pairs)


def main():
    h = read_history("examples/set-lost-update.jsonl")
    ids = [op.id for op in h.operations]
    edges = [(b, a) for b in ids for a in ids if b != a]
    subsets = [frozenset(oid for oid, include in zip(ids, bits) if include)
               for bits in product((False, True), repeat=len(ids))]
    validity = {subset: oracle(h.subset(subset).records) for subset in subsets}
    matrix, closure_comparisons, closed_count = [], 0, 0
    for number, bits in enumerate(product((False, True), repeat=len(edges))):
        pairs = [edge for edge, include in zip(edges, bits) if include]
        legal = [subset for subset in subsets if closed(subset, pairs)]
        closed_count += len(legal)
        doc = {"format": "history-witness-dependencies/v1", "history_sha256": h.digest,
               "requires": {b: [a for dependent, a in pairs if dependent == b] for b in ids}}
        graph = DependencyGraph(h, doc)
        rows = []
        for retained in legal:
            for root in sorted(retained):
                allowed = [s for s in legal if s <= retained and root not in s]
                largest = set().union(*allowed)
                expected = set(retained) - largest
                actual = graph.removal(root, retained)
                assert expected == actual, (doc, retained, root, expected, actual)
                closure_comparisons += 1
                rows.append({"retained": sorted(retained), "root": root, "expected_removed": sorted(expected)})
        report, reduced = minimize(h, dependencies=doc)
        final = frozenset(op.id for op in reduced.operations)
        assert final in legal and not validity[final]
        final_audits = []
        for root in sorted(final):
            candidates = [s for s in legal if s <= final and root not in s]
            candidate = frozenset(set().union(*candidates))
            assert validity[candidate], (doc, final, root, candidate)
            final_audits.append({"root": root, "candidate_ids": sorted(candidate), "oracle_linearizable": validity[candidate]})
        assert report["minimality"] == "dependency_closed_one_minimal"
        verified = verify_reduction(h, reduced, report, dependencies=doc)
        assert verified["valid"]
        matrix.append({"graph_index": number, "requires": doc["requires"],
                       "closed_subsets": [sorted(s) for s in legal], "closure_trials": rows,
                       "retained_ids": sorted(final), "minimality": report["minimality"],
                       "final_oracle_trials": final_audits, "report_reverified": True})
    data = {"history": list(h.records), "history_sha256": h.digest, "graphs": len(matrix),
            "closed_subsets_across_graphs": closed_count, "closure_comparisons": closure_comparisons,
            "subhistory_oracle_results": [{"ids": sorted(s), "linearizable": validity[s]} for s in subsets],
            "matrix": matrix, "all_agreed": True,
            "method": "Expected closures enumerate every dependency-closed retained subset; validity uses independent permutation oracle, not production check."}
    write_json("artifacts/v3/dependency-matrix.json", data)
    print({k: data[k] for k in ("graphs", "closed_subsets_across_graphs", "closure_comparisons", "all_agreed")})


if __name__ == "__main__":
    main()
