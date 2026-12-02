"""Small, direct specification. Enumerates cut sets; independent of the compositor."""
from fractions import Fraction
from itertools import combinations
import re

SOFT = "\u00ad"


def score_line(body, end_kind, width, previous, penalties):
    visible = body.replace(SOFT, "") + ("-" if end_kind == "soft" else "")
    # Only ordinary spaces bracketed by ink runs may expand/contract.
    gap_count = len(visible.strip(" ")) - len(visible.strip(" ").replace(" ", ""))
    natural = len(visible) * 4
    delta = 4 * width - natural
    terminal = end_kind in ("hard", "end")
    if delta < -2 * gap_count:
        return None
    if delta < 0:
        move = delta
        ratio = Fraction(move, 2 * gap_count)
    elif terminal or not gap_count:
        move, ratio = 0, Fraction(0)
    else:
        move = min(delta, 4 * gap_count)
        ratio = Fraction(move, 4 * gap_count)
    residual = delta - move
    cubic = int(80 * abs(ratio) ** 3 + Fraction(1, 2))
    fitness = (3 if residual and not terminal else
               0 if ratio < Fraction(-1, 2) else
               2 if ratio > Fraction(1, 2) else 1)
    costs = 10 + cubic + (0 if terminal else 3 * residual ** 2)
    costs += penalties[0] if end_kind == "soft" else 0
    if previous is not None:
        old_fit, old_soft = previous
        if not terminal and abs(old_fit - fitness) > 1:
            costs += penalties[2]
        if old_soft and end_kind == "soft":
            costs += penalties[1]
    return costs, (fitness, end_kind == "soft")


def enumerate_segment(s, width, penalties=(45, 160, 70)):
    candidates = []
    for match in re.finditer(r" +|\u00ad", s):
        a, b = match.span()
        if a and b < len(s) and (s[a:b] == SOFT or '\u00a0' not in (s[a-1], s[b])):
            candidates.append((a, b, "soft" if s[a:b] == SOFT else "space"))
    if len(candidates) > 14:
        raise ValueError("exhaustive reference limited to 14 optional breaks")
    best = None
    optimal_count = 0
    for size in range(len(candidates) + 1):
        for cuts in combinations(candidates, size):
            pos, total, previous = 0, 0, None
            for a, b, kind in (*cuts, (len(s), len(s), "end")):
                result = score_line(s[pos:a], kind, width, previous, penalties)
                if result is None:
                    break
                cost, previous = result
                total += cost
                pos = b
            else:
                if best is None or total < best:
                    best, optimal_count = total, 1
                elif total == best:
                    optimal_count += 1
    return best, optimal_count


def reference(text, width, penalties=(45, 160, 70)):
    lines = re.split(r"\r\n|\n", text)
    if not lines[-1]:
        lines.pop()
    total, ties = 0, 1
    for segment in lines:
        cost, count = enumerate_segment(segment, width, penalties)
        if cost is None:
            return None, 0
        total += cost
        ties *= count
    return total, ties
