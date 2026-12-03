"""Conditional OT predictions by imposing each proposed new winner in turn."""

from dataclasses import replace

from oracle import accepts, enumerate_predictions
from ranking import compare, demote, minimal_core, rival_rows
from tableau import Table, order_names


def align(training, query):
    if set(training.constraints) != set(query.constraints):
        missing = sorted(set(training.constraints) - set(query.constraints))
        extra = sorted(set(query.constraints) - set(training.constraints))
        raise ValueError(f"query constraints differ from training: missing {missing}, extra {extra}")
    positions = [query.constraints.index(name) for name in training.constraints]
    return Table(training.constraints,
                 {group: [replace(c, counts=tuple(c.counts[i] for i in positions)) for c in candidates]
                  for group, candidates in query.groups.items()})


def blocking_core(width, pending):
    core = minimal_core(width, pending)
    return [{"source": row.source, "input": row.group, "winner_line": row.winner.line,
             "rival_line": row.rival.line, "signs": row.signs} for row in core]


def predict(training, query, check=False):
    aligned = align(training, query)
    width = len(training.constraints)
    if check and width > 7:
        raise ValueError("the exhaustive oracle supports 1 to 7 constraints")
    rows = compare(training.groups)
    _, training_stuck = demote(width, rows)
    report = {"status": "training-conflict" if training_stuck else "predicted",
              "constraints": training.constraints, "inputs": {}}
    if training_stuck:
        report["training_core"] = blocking_core(width, training_stuck)
    else:
        for group, candidates in aligned.groups.items():
            records = []
            for target in candidates:
                augmented = rows + rival_rows(group, target, candidates, "query")
                stages, pending = demote(width, augmented)
                record = {"candidate": target.name, "line": target.line, "possible": not pending}
                if pending:
                    record["blocking_core"] = blocking_core(width, pending)
                else:
                    order = [col for layer, _ in stages for col in layer]
                    record["witness_order"] = order_names(training, order)
                records.append(record)
            report["inputs"][group] = records
    if check:
        report["oracle"] = verify(training, aligned, report)
    return report


def verify(training, aligned, report):
    """Use raw violation profiles only for the oracle and witness checks."""
    observations = []
    for candidates in training.groups.values():
        winner = next(c for c in candidates if c.winner)
        observations.extend((winner.counts, c.counts) for c in candidates if not c.winner)
    profiles = {group: [(c.name, c.counts) for c in candidates] for group, candidates in aligned.groups.items()}
    result = enumerate_predictions(len(training.constraints), observations, profiles)
    if (result["admissible_orders"] == 0) != (report["status"] == "training-conflict"):
        raise ValueError("oracle disagrees on training feasibility")
    for group, records in report["inputs"].items():
        vectors = dict(profiles[group])
        for record in records:
            name = record["candidate"]
            if record["possible"] != (result["unique_winner_orders"][group][name] > 0):
                raise ValueError(f"oracle disagrees on {group} {name}")
            if record["possible"]:
                order = tuple(training.constraints.index(col) for col in record["witness_order"])
                comparisons = [(vectors[name], profile) for rival, profile in vectors.items() if rival != name]
                if sorted(order) != list(range(len(training.constraints))) or not accepts(order, observations + comparisons):
                    raise ValueError(f"invalid ordering witness for {group} {name}")
    return result


def render_predictions(report):
    def pairs(core):
        return ", ".join(f"{p['source']}:{p['winner_line']}/{p['rival_line']} ({p['signs']})" for p in core)
    if report["status"] == "training-conflict":
        lines = ["TRAINING CONFLICT · no admissible order", "Core   " + pairs(report["training_core"])]
    else:
        lines = ["PREDICTED · each input is tested independently against the training data",
                 "Constraints   " + " | ".join(report["constraints"])]
        for group, records in report["inputs"].items():
            possible = sum(r["possible"] for r in records)
            lines.append(f"\n{group}   {possible} possible strict winner(s)")
            for r in records:
                note = ("possible   " + " > ".join(r["witness_order"]) if r["possible"] else
                        "impossible   core " + pairs(r["blocking_core"]))
                lines.append(f"  {r['candidate']}@{r['line']}   {note}")
    if "oracle" in report:
        lines.append(f"\nOracle verified   {report['oracle']['admissible_orders']} admissible total order(s)")
        for group, records in report["inputs"].items():
            counts = report["oracle"]["unique_winner_orders"][group]
            lines.append(f"  {group}   " + ", ".join(f"{r['candidate']} {counts[r['candidate']]}" for r in records)
                         + f", tied orders {report['oracle']['tied_orders'][group]}")
    return "\n".join(lines)
