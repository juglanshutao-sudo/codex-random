"""Contrast restricted and unrestricted transpositions on candidate labels."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

from edit_graph import shortest_script


def osa(source, target):
    """Optimal string alignment with nonoverlapping transposition blocks."""
    matrix = [list(range(len(target) + 1))]
    for i, char in enumerate(source, start=1):
        row = [i]
        matrix.append(row)
        for j, other in enumerate(target, start=1):
            cost = min(matrix[i - 1][j] + 1, row[j - 1] + 1,
                       matrix[i - 1][j - 1] + (char != other))
            if i >= 2 and j >= 2 and source[i - 2] == other and char == target[j - 2]:
                cost = min(cost, matrix[i - 2][j - 2] + 1)
            row.append(cost)
    return matrix[-1][-1]


def dl(source, target):
    """Unit-cost unrestricted edit distance via the Lowrance–Wagner recurrence."""
    m, n = len(source), len(target)
    beyond = m + n
    # A sentinel row and column make nonexistent earlier matches too expensive.
    matrix = [[beyond] * (n + 2) for _ in range(m + 2)]
    for i in range(m + 1):
        matrix[i + 1][1] = i
    for j in range(n + 1):
        matrix[1][j + 1] = j
    last_row = {}
    for i, char in enumerate(source, start=1):
        last_match = 0
        for j, other in enumerate(target, start=1):
            earlier_row = last_row.get(other, 0)
            earlier_col = last_match
            equal = char == other
            if equal:
                last_match = j
            # Delete intervening source characters, swap, then insert target gap.
            swap_cost = matrix[earlier_row][earlier_col] + (i - earlier_row - 1) + 1 + (j - earlier_col - 1)
            matrix[i + 1][j + 1] = min(matrix[i][j] + (not equal),
                                        matrix[i][j + 1] + 1,
                                        matrix[i + 1][j] + 1, swap_cost)
        last_row[char] = i
    return matrix[m + 1][n + 1]


CATEGORIES = ("same_preference", "same_tie", "tie_created", "tie_broken", "strict_reversal")


def ranking_change(left, right):
    """Classify the relation when the ranking rule changes from OSA to DL."""
    from_order = (left[0] > right[0]) - (left[0] < right[0])
    to_order = (left[1] > right[1]) - (left[1] < right[1])
    if from_order == 0:
        return "same_tie" if to_order == 0 else "tie_broken"
    if to_order == 0:
        return "tie_created"
    return "same_preference" if from_order == to_order else "strict_reversal"


def rank(query, candidates, verify=False, max_states=250_000):
    if not isinstance(query, str) or not isinstance(candidates, list):
        raise ValueError("expected a string query and an array of candidate strings")
    if not candidates or any(not isinstance(word, str) for word in candidates):
        raise ValueError("candidates must contain at least one string")
    if len(candidates) != len(set(candidates)):
        raise ValueError("candidate strings must be distinct")
    rows, pairs = [], []
    for word in candidates:
        restricted, unrestricted = osa(query, word), dl(query, word)
        row = {"candidate": word, "osa": restricted, "dl": unrestricted, "gap": restricted - unrestricted}
        if verify:
            row["oracle_path"] = shortest_script(query, word, max_states)
            row["oracle_agrees"] = len(row["oracle_path"]) - 1 == unrestricted
        rows.append(row)
    for a, b in combinations(rows, 2):
        change = ranking_change((a["osa"], a["dl"]), (b["osa"], b["dl"]))
        pairs.append({"left": a["candidate"], "right": b["candidate"], "change": change})
    winners = {}
    for field in ("osa", "dl"):
        best = min(r[field] for r in rows)
        winners[field] = [r["candidate"] for r in rows if r[field] == best]
    return {"query": query, "candidates": rows, "winners": winners, "pairs": pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON file with query and candidates, or - for stdin")
    parser.add_argument("--oracle", action="store_true", help="add independent shortest edit scripts")
    parser.add_argument("--max-states", type=int, default=250_000, help="per-candidate oracle state budget")
    args = parser.parse_args()
    try:
        payload = json.loads(sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("expected a JSON object with query and candidates")
        result = rank(payload.get("query"), payload.get("candidates"), args.oracle, args.max_states)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(any(not r.get("oracle_agrees", True) for r in result["candidates"]))


if __name__ == "__main__":
    sys.exit(main())
