"""Formal and declared-dependency reduction, with bounded claim verification."""
from time import monotonic
from .search import check, Limits
from .history import HistoryError, canonical
from .dependencies import DependencyGraph

REPORT_FORMAT = "history-witness-reduction/v2"


class _ReductionBudget(Exception):
    pass


class _Session:
    def __init__(self, limits, max_checks, total_seconds, checker):
        self.limits = limits or Limits()
        self.limits.validate()
        if type(max_checks) is not int or max_checks < 1:
            raise HistoryError("max_checks must be a positive integer")
        if type(total_seconds) not in (int, float) or not 0 < total_seconds < float("inf"):
            raise HistoryError("total_seconds must be positive and finite")
        self.max_checks, self.total_seconds, self.checker = max_checks, total_seconds, checker
        self.started, self.calls = monotonic(), 0

    def checkpoint(self):
        if monotonic() - self.started >= self.total_seconds:
            raise _ReductionBudget("total_time_budget")

    def run(self, history):
        remaining = self.total_seconds - (monotonic() - self.started)
        if self.calls >= self.max_checks or remaining <= 0:
            return {"status": "unknown", "reason": "reduction_budget"}
        self.calls += 1
        limits = Limits(self.limits.states, self.limits.steps, min(self.limits.seconds, remaining))
        return self.checker(history, limits)

    def elapsed(self):
        return round(monotonic() - self.started, 6)


def _graph(history, dependencies):
    if dependencies is None:
        return None
    data = dependencies.document if isinstance(dependencies, DependencyGraph) else dependencies
    return DependencyGraph(history, data)


def _candidate_groups(current, graph, checkpoint):
    """One deterministic candidate per distinct root-removal closure.

    Root grouping matters for cycles: several roots can denote the same removal.
    Local minimality is over *every root*, not only over one representative ID.
    """
    ids = [op.id for op in current.operations]
    retained = set(ids)
    grouped = {}
    for root in ids:
        checkpoint()
        remove = graph.removal(root, retained, checkpoint) if graph else {root}
        key = tuple(oid for oid in ids if oid in remove)
        if key not in grouped:
            grouped[key] = {"roots": [], "removed_ids": list(key)}
        grouped[key]["roots"].append(root)
    return list(grouped.values())


def _trial(current, item):
    removed = set(item["removed_ids"])
    candidate = current.subset(op.id for op in current.operations if op.id not in removed)
    metadata = {**item, "candidate_sha256": candidate.digest,
                "candidate_operations": len(candidate.operations)}
    return candidate, metadata


def minimize(history, limits=None, max_checks=200, total_seconds=30, checker=check, *, dependencies=None):
    """Return (report, unchanged-event failing subhistory).

    With explicit dependencies, retained subsets must be closed under requires.
    `dependency_closed_one_minimal` proves each *single root closure deletion*
    passes. It does not assert minimum cardinality, all-subset minimality or a
    physically replayable causal execution. No relation is inferred from values.
    """
    session = _Session(limits, max_checks, total_seconds, checker)
    graph = _graph(history, dependencies)
    mode = "declared_dependencies" if graph else "formal"
    complete_label = "dependency_closed_one_minimal" if graph else "one_minimal"
    base = {"format": REPORT_FORMAT, "mode": mode,
            "minimality_scope": "single_root_dependency_closure" if graph else "single_operation",
            "original_sha256": history.digest, "original_operations": len(history.operations),
            "dependencies": graph.document if graph else None,
            "dependencies_sha256": graph.digest if graph else None,
            "claims_causal_replay": False, "claims_global_minimum": False}
    first = session.run(history)
    if first["status"] != "nonlinearizable":
        return {**base, "status": first["status"], "reason": "requires_proven_failure", "checks": session.calls,
                "minimality": "not_attempted", "analysis": first, "final_trials": [],
                "elapsed_seconds": session.elapsed()}, history
    current, evidence, final_trials = history, [], []
    while True:
        changed, all_decided = False, True
        final_trials = []
        try:
            groups = _candidate_groups(current, graph, session.checkpoint)
            for item in groups:
                session.checkpoint()
                candidate, metadata = _trial(current, item)
                result = session.run(candidate)
                entry = {**metadata, "status": result["status"], "reason": result["reason"]}
                final_trials.append(entry)
                evidence.append({**entry, "from_sha256": current.digest,
                                 "from_operations": len(current.operations),
                                 "removed": item["roots"][0]})
                if result["status"] == "nonlinearizable":
                    current = candidate
                    changed = True
                    break
                if result["status"] == "unknown":
                    all_decided = False
                    if session.calls >= session.max_checks:
                        break
        except _ReductionBudget:
            all_decided = False
        if not changed:
            break
        # Restart: deleting operations need not preserve failure monotonically.
    if graph:
        graph.require_closed(op.id for op in current.operations)
    return {**base, "status": "nonlinearizable",
            "reason": "dependency_closure_reduction" if graph else "deletion_reduction",
            "checks": session.calls, "minimality": complete_label if all_decided else "incomplete",
            "operations": len(current.operations), "reduced_sha256": current.digest,
            "retained_ids": [op.id for op in current.operations], "trials": evidence,
            "final_trials": final_trials, "closure_preserved": True if graph else None,
            "projected_dependencies": graph.project(current) if graph else None,
            "elapsed_seconds": session.elapsed()}, current


def verify_reduction(original, reduced, report, limits=None, max_checks=200, total_seconds=30,
                     checker=check, *, dependencies=None):
    """Check the claimed relation and independently rerun final validity trials.

    The final subset and every candidate are reconstructed from original events;
    report statuses/digests are not used as a search oracle. This verifies a
    declaration-bound finite-history claim, not the truth of user dependencies.
    """
    session = _Session(limits, max_checks, total_seconds, checker)
    if type(report) is not dict or report.get("format") != REPORT_FORMAT:
        raise HistoryError(f"reduction report must use {REPORT_FORMAT}")
    mode = report.get("mode")
    if mode not in ("formal", "declared_dependencies"):
        raise HistoryError("unknown reduction mode")
    if report.get("status") != "nonlinearizable":
        raise HistoryError("report does not claim a proven failing subhistory")
    if report.get("original_sha256") != original.digest or report.get("reduced_sha256") != reduced.digest:
        raise HistoryError("reduction report history digest mismatch")
    ids = [op.id for op in reduced.operations]
    if not set(ids) <= {op.id for op in original.operations}:
        raise HistoryError("reduced history contains operations absent from original")
    if report.get("retained_ids") != ids or original.subset(ids).digest != reduced.digest:
        raise HistoryError("reduced history is not the exact declared original event subsequence")
    if report.get("operations") != len(ids) or report.get("original_operations") != len(original.operations):
        raise HistoryError("reduction operation counts mismatch")
    graph = _graph(original, report.get("dependencies"))
    if (mode == "declared_dependencies") != (graph is not None):
        raise HistoryError("reduction mode disagrees with embedded dependencies")
    if graph:
        graph.require_closed(ids)
        if report.get("dependencies_sha256") != graph.digest:
            raise HistoryError("dependency declaration digest mismatch")
        if canonical(report.get("projected_dependencies")) != canonical(graph.project(reduced)):
            raise HistoryError("projected dependency declaration mismatch")
        if dependencies is not None and _graph(original, dependencies).digest != graph.digest:
            raise HistoryError("report dependencies differ from supplied declaration")
    elif dependencies is not None or report.get("dependencies_sha256") is not None or report.get("projected_dependencies") is not None:
        raise HistoryError("formal reduction must not claim dependency constraints")
    complete_label = "dependency_closed_one_minimal" if graph else "one_minimal"
    minimality = report.get("minimality")
    if minimality not in (complete_label, "incomplete"):
        raise HistoryError("minimality label disagrees with reduction mode")
    expected_scope = "single_root_dependency_closure" if graph else "single_operation"
    if report.get("minimality_scope") != expected_scope:
        raise HistoryError("invalid minimality scope")
    if report.get("claims_causal_replay") is not False or report.get("claims_global_minimum") is not False:
        raise HistoryError("unsupported causal replay or global minimality claim")
    checked_trials = []

    def unknown(reason):
        return {"status": "unknown", "valid": None, "reason": reason, "checks": session.calls,
                "mode": mode, "claimed_minimality": minimality, "checked_trials": checked_trials,
                "elapsed_seconds": session.elapsed()}

    failure = session.run(reduced)
    if failure["status"] == "unknown":
        return unknown(failure["reason"])
    if failure["status"] != "nonlinearizable":
        raise HistoryError("claimed reduced failure is actually linearizable")
    if minimality == complete_label:
        try:
            groups = _candidate_groups(reduced, graph, session.checkpoint)
            declared = report.get("final_trials")
            if type(declared) is not list or len(declared) != len(groups):
                raise HistoryError("final minimality audit omits or duplicates a removal closure")
            for item, saved in zip(groups, declared):
                session.checkpoint()
                candidate, metadata = _trial(reduced, item)
                if type(saved) is not dict or any(saved.get(k) != v for k, v in metadata.items()) or saved.get("status") != "linearizable":
                    raise HistoryError("final minimality audit does not match reconstructed candidates")
                result = session.run(candidate)
                checked_trials.append({**metadata, "status": result["status"], "reason": result["reason"]})
                if result["status"] == "unknown":
                    return unknown(result["reason"])
                if result["status"] != "linearizable":
                    raise HistoryError(f"claimed minimality is false: removing {metadata['removed_ids']} still fails")
        except _ReductionBudget as exc:
            return unknown(str(exc))
    return {"status": "verified", "valid": True, "mode": mode, "minimality": minimality,
            "verified_claim": complete_label if minimality == complete_label else "failing_closed_subhistory" if graph else "failing_formal_subhistory",
            "original_sha256": original.digest, "reduced_sha256": reduced.digest,
            "dependencies_sha256": graph.digest if graph else None,
            "checks": session.calls, "checked_trials": checked_trials,
            "elapsed_seconds": session.elapsed(), "claims_causal_replay": False,
            "claims_global_minimum": False}
