"""Show how the complete suggested assignment changes if one proposed link is forbidden."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from folio import assignment_inputs, connect, context
from linkage import assign


def counterfactual(matrix, left):
    before = set(assign(matrix))
    chosen = next((j for i, j in before if i == left), None)
    if chosen is None:
        raise ValueError("no current suggestion for this left record")
    alternative = [row.copy() for row in matrix]
    alternative[left][chosen] = 0
    after = set(assign(alternative))
    loss = sum(matrix[i][j] for i, j in before - after) - sum(matrix[i][j] for i, j in after - before)
    return before, after, loss


def explain(case, left):
    with closing(connect(case)) as db:
        db.execute("BEGIN")
        meta, decisions = context(db)
    lefts, rights, weights, _, _, _, _ = assignment_inputs(meta, decisions)
    if left not in lefts:
        raise ValueError(f"unknown left record: {left}")
    before, after, loss = counterfactual(weights, lefts.index(left))

    def links(pairs):
        return [dict(left_id=lefts[i], right_id=rights[j], weight=weights[i][j],
                     left_source=meta["left"][lefts[i]]["source"],
                     right_source=meta["right"][rights[j]]["source"])
                for i, j in sorted(pairs)]

    return dict(case_id=meta["case_id"], revision=meta["revision"], left_id=left,
                removed=links(before - after), added=links(after - before), objective_loss=loss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("left_id")
    args = parser.parse_args()
    try:
        print(json.dumps(explain(args.case, args.left_id), indent=2, ensure_ascii=False))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
