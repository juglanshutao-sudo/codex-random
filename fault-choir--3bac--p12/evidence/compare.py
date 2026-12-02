"""Compare an ordered first-split batch to a pair-covering batch on two fixtures."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import choir


def compare(name, seed):
    circuit = choir.parse_circuit((ROOT / "examples" / (name + ".bench")).read_text())
    solver = choir.Simulator(circuit)
    groups = choir.refine([list(range(len(circuit.hypotheses)))], solver.responses(seed))
    first_split = []
    for i in range(2**len(seed)):
        pattern = format(i, f"0{len(seed)}b")
        after = choir.refine(groups, solver.responses(pattern))
        if len(after) > len(groups):
            first_split.append(pattern)
            groups = after
    r = choir.analyze(circuit, [seed])
    labels = circuit.hypotheses
    baseline = {frozenset(labels[i] for i in g) for g in groups}
    same_partition = baseline == set(map(frozenset, r["final_classes"]))
    assert same_partition
    print(f"{name}: seed {seed}; initial tied pairs {r['initial_tied_pairs']}")
    print("  first-split additions", " ".join(first_split))
    print("  covering additions   ", " ".join(r["additional"]))
    print(f"  final tied pairs {r['final_tied_pairs']}; same partition {same_partition}")
    print("  minimum additions proven in pool", r["compaction"]["minimum_additions_proven_in_pool"])


if __name__ == "__main__":
    compare("mux", "000")
    compare("taps", "00")
