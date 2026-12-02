"""An independently specified four-period shipment and backorder ledger."""
import csv
import sys


def probe():
    # No outside supply. One three-piece batch dispatched t=0, lead=2.
    store, depot, owed, road = 1, 3, 0, {}
    rows = []
    for t, demand in enumerate((2, 1, 2, 0)):
        receipt = road.pop(t, 0)
        store += receipt
        old_fill = min(owed, store)
        owed -= old_fill
        store -= old_fill
        if t == 0:
            road[t + 2] = 3
            depot -= 3
        immediate = min(store, demand)
        store -= immediate
        owed += demand - immediate
        rows.append((t, demand, receipt, old_fill, immediate, owed, store, depot, sum(road.values())))
    assert [(r[4], r[5]) for r in rows] == [(1, 1), (0, 2), (1, 1), (0, 1)]
    return rows


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("t demand receipt old_fill immediate backlog store depot in_transit".split())
    w.writerows(probe())
