"""Enumerate minimal clause conflicts for classroom-sized formulas."""
from itertools import combinations
import json
from pathlib import Path
import tempfile

MAX_SOURCE_CLAUSES = 16
MAX_RESULTS = 32
MAX_SUBSETS = 1 << MAX_SOURCE_CLAUSES


def variable_column(variable, rows):
    """Bit r is the truth value of this variable in assignment number r."""
    half_run = 1 << (variable - 1)
    column = ((1 << half_run) - 1) << half_run
    width = 2 * half_run
    while width < rows:
        column |= column << width
        width *= 2
    return column


def enumerate_cores(formula, max_results, max_subsets):
    clause_count = len(formula.clauses)
    if clause_count > MAX_SOURCE_CLAUSES:
        raise ValueError(f"alternatives profile limit: {MAX_SOURCE_CLAUSES} source clauses")
    if not 1 <= max_results <= MAX_RESULTS or not 1 <= max_subsets <= MAX_SUBSETS:
        raise ValueError(f"max-results must be 1..{MAX_RESULTS} and max-subsets 1..{MAX_SUBSETS}")
    row_count = 1 << formula.variables
    universe = (1 << row_count) - 1
    columns = {v: variable_column(v, row_count) for v in range(1, formula.variables + 1)}
    clause_rows = {}
    for cid, clause in enumerate(formula.clauses, 1):
        satisfied = 0
        for lit in clause:
            column = columns[abs(lit)]
            satisfied |= column if lit > 0 else universe ^ column
        clause_rows[cid] = satisfied

    def matching(ids):
        rows = universe
        for cid in ids:
            rows &= clause_rows[cid]
        return rows

    def first_model(rows):
        assignment = (rows & -rows).bit_length() - 1
        return [bool(assignment & (1 << i)) for i in range(formula.variables)]

    schema = {"format": "clause-court/1", "sha256": formula.digest}
    files = {}
    report = {"format": "clause-court/alternatives-1", "sha256": formula.digest,
              "max_results": max_results, "max_subsets": max_subsets,
              "examined_subsets": 0, "total_subsets": 2 ** clause_count,
              "complete": True, "stop_reason": "exhausted", "cores": []}
    all_rows = matching(clause_rows)
    if all_rows:
        files["sat.json"] = {**schema, "status": "SAT", "model": first_model(all_rows)}
        report.update(status="SAT", stop_reason="satisfying-model", sat_certificate="sat.json")
        return report, files

    # Strict subsets are visited first. An UNSAT set with no known core inside is minimal.
    report["status"] = "UNSAT"
    known = []
    for size in range(clause_count + 1):
        for candidate in combinations(clause_rows, size):
            if report["examined_subsets"] == max_subsets:
                report.update(complete=False, stop_reason="subset-budget")
                return report, files
            report["examined_subsets"] += 1
            chosen = frozenset(candidate)
            if any(core <= chosen for core in known) or matching(candidate):
                continue
            if len(known) == max_results:
                report.update(complete=False, stop_reason="additional-core-found")
                return report, files
            known.append(chosen)
            witnesses = [{"removed": cid, "model": first_model(matching(chosen - {cid}))}
                         for cid in candidate]
            name = f"core-{len(known):03d}.json"
            files[name] = {**schema, "status": "UNSAT", "core": list(candidate), "witnesses": witnesses}
            report["cores"].append({"ids": list(candidate), "certificate": name})
    return report, files


def write_bundle(formula, output, max_results, max_subsets):
    if output.exists() or output.is_symlink():
        raise ValueError(f"choose a new output directory: {output}")
    report, files = enumerate_cores(formula, max_results, max_subsets)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        for name, contents in {**files, "manifest.json": report}.items():
            (stage / name).write_text(json.dumps(contents, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return report
