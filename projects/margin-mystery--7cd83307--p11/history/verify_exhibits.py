"""Check the four ending exhibits using independent string predicates."""
from collections import Counter
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Case


def predicts(q, reading):
    a, b = q.letters[:2]
    if q.craft == "ink":
        return reading.find(a) < reading.find(b)
    if q.craft == "seam":
        return a+b in reading or b+a in reading
    return "".join(x for x in reading if x in q.letters)[1] == b


def audit():
    counts = Counter()
    for mode in ("apprentice", "binder"):
        board = Case("folio", mode).bench
        for secret in board.orders:
            for condition in ("correct_ambiguous", "wrong_compatible", "wrong_contradicted", "certified"):
                c = Case("folio", mode)
                c.secret = secret
                first = board.question("ink", "AB")
                if condition == "certified":
                    while c.worlds.bit_count() > 1:
                        c.ask(board.plan(c.worlds, c.left)[1])
                else:
                    c.ask(first)
                if condition == "wrong_compatible":
                    submitted = next(p for p in board.orders if p != secret
                                     and predicts(first,p) == predicts(first,secret))
                elif condition == "wrong_contradicted":
                    submitted = next(p for p in board.orders if predicts(first,p) != predicts(first,secret))
                else:
                    submitted = secret
                c.bind(submitted)
                left = c.left
                proof = c.proof()
                if condition == "certified":
                    for row in proof["proof_without_each_entry"]:
                        omit, admitted = row["omit_entry"], row["admitted_order"]
                        assert admitted != secret
                        for i in proof["minimum_entry_numbers"]:
                            q, yes = c.entries[i-1]
                            assert (predicts(q,admitted) == yes) == (i != omit)
                        counts["minimum_basis_omissions_verified"] += 1
                else:
                    item = proof["distinguishing_interview"]
                    q = board.question(item["witness"],item["folios"])
                    for name in ("submitted","comparison"):
                        assert predicts(q,item[name]) == item[name+"_yes"]
                    assert item["submitted_yes"] != item["comparison_yes"]
                    assert item["filed_entry"] == (1 if condition == "wrong_contradicted" else None)
                    if not item["filed_entry"]:
                        counts["unasked_separators_verified"] += 1
                    else:
                        counts["filed_separators_verified"] += 1
                assert c.left == left
                counts[condition] += 1
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
