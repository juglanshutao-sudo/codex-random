"""Four-connected components on native rows, with range records staged on disk."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3

import numpy as np

KINDS = ("missing_uncertainty", "orphan_uncertainty", "negative_uncertainty", "over_threshold")


@dataclass
class Region:
    seed: int
    count: int
    bottom: int
    left: int
    top: int
    right: int

    def absorb(self, other):
        self.count += other.count
        self.bottom = min(self.bottom, other.bottom)
        self.left = min(self.left, other.left)
        self.top = max(self.top, other.top)
        self.right = max(self.right, other.right)


def intervals(mask):
    """Half-open column spans; adjacent runs in different rows connect only on overlap."""
    if not mask.any():
        return
    changes = np.flatnonzero(mask[1:] != mask[:-1]) + 1
    starts = [0, *changes] if mask[0] else changes.tolist()
    if mask[-1]:
        starts.append(mask.size)
    for i in range(0, len(starts), 2):
        yield int(starts[i]), int(starts[i+1])


class Frontier:
    def __init__(self, kind, width, store):
        self.kind = kind
        self.width = width
        self.store = store
        self.previous = []
        self.active = {}

    def advance(self, row, ranges):
        previous = self.previous
        current = []
        merged = {}
        left = 0

        def root(seed):
            while seed in merged:
                seed = merged[seed]
            return seed

        for lo, hi in ranges:
            while left < len(previous) and previous[left][1] <= lo:
                left += 1
            pos = left
            neighbors = set()
            while pos < len(previous) and previous[pos][0] < hi:
                neighbors.add(root(previous[pos][2]))
                pos += 1
            span = Region(row*self.width+lo, hi-lo, row, lo, row, hi-1)
            if neighbors:
                seed = min(neighbors)
                dest = self.active[seed]
                dest.absorb(span)
                for other in neighbors - {seed}:
                    dest.absorb(self.active.pop(other))
                    merged[other] = seed
                    self.store.redirect(self.kind, other, seed)
            else:
                seed = span.seed
                self.active[seed] = span
            current.append((lo, hi, seed))
        self.store.ranges(self.kind, row, current)
        self.previous = [(lo, hi, root(seed)) for lo,hi,seed in current]
        live = {seed for _,_,seed in self.previous}
        for seed in self.active.keys() - live:
            self.store.finish(self.kind, self.active.pop(seed))


class RegionStore:
    def __init__(self, folder, width, detail):
        self.path = Path(folder)/".ranges.sqlite"
        self.db = sqlite3.connect(self.path)
        self.keep_runs = detail != "regions"
        self.db.executescript("""
            PRAGMA journal_mode=OFF;
            PRAGMA synchronous=OFF;
            PRAGMA temp_store=FILE;
            PRAGMA cache_size=-2048;
            CREATE TABLE regions(kind,seed,n,b,l,t,r,PRIMARY KEY(kind,seed)) WITHOUT ROWID;
            CREATE TABLE links(kind,child,target,PRIMARY KEY(kind,child)) WITHOUT ROWID;
            CREATE TABLE runs(kind,seed,row,lo,hi);
        """)
        self.frontiers = [Frontier(i, width, self) for i in range(len(KINDS))]

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.db.close()
        self.path.unlink(missing_ok=True)

    def feed(self, kind, row, mask):
        self.frontiers[kind].advance(row, intervals(mask))

    def redirect(self,kind,child,target):
        if self.keep_runs:
            self.db.execute("INSERT INTO links VALUES (?,?,?)",(kind,child,target))

    def ranges(self,kind,row,items):
        if self.keep_runs:
            self.db.executemany("INSERT INTO runs VALUES (?,?,?,?,?)",
                                ((kind,seed,row,lo,hi) for lo,hi,seed in items))

    def finish(self,kind,component):
        c = component
        self.db.execute("INSERT INTO regions VALUES (?,?,?,?,?,?,?)",
                        (kind,c.seed,c.count,c.bottom,c.left,c.top,c.right))

    def summarize(self):
        for f in self.frontiers:
            f.advance(0, ())
        if self.keep_runs:
            # Merge always points to a strictly earlier seed. Ascending traversal flattens
            # chains without recursion, including provisional regions merged on later rows.
            for kind,child,parent in self.db.execute("SELECT kind,child,target FROM links ORDER BY kind,child"):
                self.db.execute("""UPDATE links SET target=COALESCE(
                    (SELECT target FROM links WHERE kind=? AND child=?),?) WHERE kind=? AND child=?""",
                    (kind,parent,parent,kind,child))
            self.db.execute("""UPDATE runs SET seed=COALESCE(
                (SELECT target FROM links WHERE kind=runs.kind AND child=runs.seed),seed)""")
            self.db.execute("CREATE INDEX ordered_runs ON runs(kind,seed,row,lo)")
        return self.db.execute("SELECT kind,seed,n,b,l,t,r FROM regions ORDER BY kind,seed")

    def members(self, kind, seed):
        return self.db.execute("SELECT row,lo,hi FROM runs WHERE kind=? AND seed=? ORDER BY row,lo",
                               (kind,seed))
