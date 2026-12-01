"""Measure the compact certificate and the size of a reproducible conflicting slice."""
import json
from unifytrace import run
from verify import check

duplicated = "\n".join(f"?x{i}=pair(?x{i+1},?x{i+1})" for i in range(200))
large = run(duplicated)
check(duplicated, large)
noisy = "\n".join(["?x=f(?a)"] + [f"?noise{i}=g(?a)" for i in range(254)] + ["?x=h(?b)"])
bad = run(noisy)
check(noisy, bad)
print(json.dumps({
    "repeated_pair_levels": 200,
    "leaf_occurrences_in_fully_expanded_x0": str(2**200),
    "certificate_dag_nodes": len(large["nodes"]),
    "certificate_bindings": len(large["bindings"]),
    "input_equations_before_and_including_failure": len(noisy.splitlines()),
    "verified_deletion_minimal_source_lines": bad["core_lines"],
}, indent=2))
