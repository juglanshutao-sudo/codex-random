"""Replay a complete lottery certificate against the source roster."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path

from panel import MAX_BOOKS, MAX_TICKETS, MAX_WORK, feasible


def require(ok, field):
    if not ok:
        raise ValueError(f"未通过核验：{field}")


def same(actual, expected, field):
    # JSON has distinct booleans and integers; Python's equality conflates them.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), field)


def score(counts):
    return min(counts), -sum(c**2 for c in counts)


def tally(book, panels, n):
    counts = [0] * n
    for j in book:
        for i in panels[j]:
            counts[i] += 1
    return counts


def weights_for(book, m):
    freq = Counter(book)
    return [freq[j] for j in range(m)]


def replay_repair(book, panels, n):
    swaps = 0
    while True:
        base = tally(book, panels, n)
        best = score(base)
        chosen = None
        for old in sorted(set(book)):
            reduced = base.copy()
            for i in panels[old]:
                reduced[i] -= 1
            for new, panel in enumerate(panels):
                counts = reduced.copy()
                for i in panel:
                    counts[i] += 1
                candidate = score(counts)
                if candidate > best:
                    chosen, best = (old, new), candidate
        if chosen is None:
            return book, swaps
        old, new = chosen
        book = list(book)
        book.remove(old)
        book.append(new)
        swaps += 1


def replay_optimum(panels, n, b):
    m = len(panels)
    sequences = m**b
    if sequences * b <= 200_000:
        books = sorted({tuple(sorted(seq)) for seq in product(range(m), repeat=b)})
        method = f"{sequences} 个有序票串去重"
    else:
        # Stars and bars: strictly increasing slots minus their offsets give
        # every nondecreasing sequence, in lexical order, exactly once.
        books = (tuple(value-i for i,value in enumerate(slots))
                 for slots in combinations(range(m+b-1), b))
        method = "隔板组合枚举"
    best = None
    ties = 0
    for book in books:
        candidate = score(tally(book, panels, n))
        if best is None or candidate[0] > best[0]:
            ties = 0
        if best is None or candidate[0] >= best[0]:
            ties += 1
        if best is None or candidate > best:
            best, winner = candidate, book
    return winner, ties, method


def verify_metrics(data, ids, panels, book, name):
    counts = dict(zip(ids, tally(book, panels, len(ids)), strict=True))
    minimum = min(counts.values())
    expected = dict(denominator=len(book), weights=weights_for(book, len(panels)),
                    support=len(set(book)), counts=counts,
                    marginals={i:str(Fraction(v,len(book))) for i,v in counts.items()},
                    minimum=str(Fraction(minimum,len(book))),
                    least=[i for i in ids if counts[i] == minimum])
    same(data, expected, name)


def verify(case, row):
    require(isinstance(row, dict), "证书对象")
    b = row.get("budget")
    require(type(b) is int and 1 <= b <= MAX_TICKETS, "budget")
    ids, panels = feasible(case)
    header = {"title":case["title"], "seats":case["seats"], "budget":b, "ids":ids,
              "panels":[[ids[i] for i in panel] for panel in panels],
              "status":"ok" if panels else "infeasible"}
    if not panels:
        same(row, header, "空可行集字段")
        return "配额无可行委员会，票数与空结果结构已复核。"
    methods = {"uniform","rounded","repaired","optimal"}
    fields = set(header) | methods | {"books","maximin_books","structural_zero","swaps"}
    same(sorted(row), sorted(fields), "证书字段")
    for field,value in header.items():
        same(row[field], value, field)
    m, n = len(panels), len(ids)
    books = comb(m+b-1, b)
    require(books <= MAX_BOOKS and books*(b*case["seats"]+n+m) <= MAX_WORK, "搜索规模")
    same(row["books"], books, "books")
    covered = {i for panel in panels for i in panel}
    same(row["structural_zero"], [key for i,key in enumerate(ids) if i not in covered], "structural_zero")
    rounded = [i % m for i in range(b)]
    repaired, swaps = replay_repair(rounded, panels, n)
    winner, ties, method = replay_optimum(panels, n, b)
    same(row["swaps"], swaps, "swaps")
    same(row["maximin_books"], ties, "maximin_books")
    for label,book in (("uniform",range(m)), ("rounded",rounded), ("repaired",repaired), ("optimal",winner)):
        verify_metrics(row[label], ids, panels, book, label)
    return f"四列票重、分母与边际一致。{method}核对 {books} 种票册，修补步数、最优值、二级决胜及主目标并列数一致。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    try:
        print(verify(json.loads(args.case.read_text()), json.loads(args.certificate.read_text())))
    except (ValueError, OSError, KeyError, TypeError, IndexError) as error:
        parser.exit(1, f"票册或输入未通过校验。{error}\n")


if __name__ == "__main__":
    main()
