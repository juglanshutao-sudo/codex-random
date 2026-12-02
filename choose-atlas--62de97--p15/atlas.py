"""Lexicographic k-combinations and transactional resumable shard enumeration."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

ORDER = "lex-zero-based-v1"


def total(n, k):
    if type(n) is not int or type(k) is not int or not 0 <= k <= n:
        raise ValueError("require integer 0 <= k <= n")
    return math.comb(n, k)


def rank(n, k, items):
    total(n, k)
    if len(items) != k:
        raise ValueError("combination must contain exactly k positions")
    start = 0
    result = 0
    for j, x in enumerate(items):
        left = k - j
        if type(x) is not int or not start <= x <= n-left:
            raise ValueError("positions must increase strictly inside [0,n)")
        result += math.comb(n-start, left) - math.comb(n-x, left)
        start = x+1
    return result


def unrank(n, k, i):
    size = total(n, k)
    if type(i) is not int or not 0 <= i < size:
        raise ValueError("rank outside [0,C(n,k))")
    start = 0
    result = []
    for left in range(k, 0, -1):
        # Skip consecutive prefix blocks using their exact hockey-stick sum.
        base = math.comb(n-start, left)
        lo, hi = start, n-left
        while lo < hi:
            mid = (lo+hi+1)//2
            if base - math.comb(n-mid, left) <= i:
                lo = mid
            else:
                hi = mid-1
        result.append(lo)
        i -= base - math.comb(n-lo, left)
        start = lo+1
    return result


def advance(n, items):
    for j in range(len(items)-1, -1, -1):
        if items[j] < n - len(items) + j:
            items[j] += 1
            for a in range(j+1, len(items)):
                items[a] = items[a-1]+1
            return
    raise ValueError("no successor")


def shard(size, parts, part):
    if parts <= 0 or not 0 <= part < parts:
        raise ValueError("require parts > 0 and 0 <= part < parts")
    q, r = divmod(size, parts)
    start = part*q + min(part, r)
    return start, start + q + (part < r)


def universe_id(path, n):
    if path is None:
        return "integer-positions"
    labels = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(labels, list) or len(labels) != n or not all(isinstance(x, str) for x in labels):
        raise ValueError("universe must contain one string label per position")
    if len(set(labels)) != n:
        raise ValueError("universe labels must be unique")
    canonical = json.dumps(labels, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def init(path, n, k, parts, part, universe=None):
    lo, hi = shard(total(n, k), parts, part)
    identity = universe_id(universe, n)
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".choose-") as temp:
        db = sqlite3.connect(temp.name)
        try:
            with db:
                db.execute("CREATE TABLE job (id INTEGER PRIMARY KEY CHECK(id=1), ordering TEXT, n TEXT, k TEXT, lo TEXT, hi TEXT, cursor TEXT)")
                db.execute("CREATE TABLE partition (part TEXT, parts TEXT, universe TEXT)")
                db.execute("INSERT INTO partition VALUES(?,?,?)",(str(part),str(parts),identity))
                db.execute("CREATE TABLE output (seq INTEGER PRIMARY KEY, rank TEXT UNIQUE, items TEXT)")
                db.execute("INSERT INTO job VALUES(1,?,?,?,?,?,?)",
                           (ORDER, *map(str,(n,k,lo,hi,lo))))
        finally:
            db.close()
        os.link(temp.name, path)  # atomic no-clobber installation on the same filesystem


def connect(path, readonly=False):
    uri = Path(path).resolve().as_uri() + ("?mode=ro" if readonly else "?mode=rw")
    return sqlite3.connect(uri, uri=True, timeout=30)


def state(db):
    row = db.execute("SELECT ordering,n,k,lo,hi,cursor FROM job WHERE id=1").fetchone()
    if not row or row[0] != ORDER:
        raise ValueError("unknown job or ordering")
    n,k,lo,hi,cursor = map(int,row[1:])
    if not 0 <= lo <= cursor <= hi <= total(n,k):
        raise ValueError("invalid checkpoint range")
    return n,k,lo,hi,cursor


def status(record):
    n,k,lo,hi,cursor = record
    return dict(order=ORDER,n=n,k=k,start=str(lo),stop=str(hi),
                next=str(cursor),remaining=str(hi-cursor),complete=cursor==hi)


def step(db, limit):
    if limit < 1:
        raise ValueError("limit must be positive")
    with db:
        db.execute("BEGIN IMMEDIATE")
        n,k,lo,hi,cursor = state(db)
        stop = min(hi, cursor+limit)
        if cursor < stop:
            values = unrank(n,k,cursor)
            for index in range(cursor,stop):
                db.execute("INSERT INTO output(rank,items) VALUES(?,?)",
                           (str(index), json.dumps(values,separators=(',',':'))))
                if index+1 < stop:
                    advance(n,values)
            db.execute("UPDATE job SET cursor=? WHERE id=1",(str(stop),))
        return status((n,k,lo,hi,stop))


def header(db):
    n, k, lo, hi, cursor = state(db)
    if cursor != hi:
        raise ValueError(f"incomplete shard: next {cursor}, stop {hi}")
    modern = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='partition'").fetchone()
    if modern:
        records = db.execute("SELECT part, parts, universe FROM partition LIMIT 2").fetchall()
        if len(records) != 1:
            raise ValueError("expected one partition descriptor")
        part, parts = map(int, records[0][:2])
        identity = records[0][2]
        if (lo, hi) != shard(total(n, k), parts, part):
            raise ValueError("partition bounds do not match job range")
    else:
        part, parts, identity = None, None, "legacy-positions"
    return n, k, lo, hi, part, parts, identity


def inspect_partition(path):
    db = connect(path, readonly=True)
    try:
        db.execute("BEGIN")
        return header(db)
    finally:
        db.close()


def collect(paths, output=None, part_range=None, universe=None):
    if not paths:
        raise ValueError("supply at least one shard")
    descriptors = []
    for path in paths:
        try:
            descriptors.append((inspect_partition(path), path))
        except (sqlite3.Error, ValueError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
    n, k, _, _, _, parts, identity = descriptors[0][0]
    if any((h[0], h[1], h[5], h[6]) != (n, k, parts, identity) for h, _ in descriptors):
        raise ValueError("inconsistent n/k, partition count, format or ordered universe")
    if universe is not None and identity != universe_id(universe, n):
        raise ValueError("ordered universe differs from requested labels")
    if parts is None:
        if part_range:
            raise ValueError("legacy partitions have no part indices; full rank coverage only")
        descriptors.sort(key=lambda row: (row[0][2], row[0][3]))
        if len({(h[2],h[3]) for h,_ in descriptors}) != len(descriptors):
            raise ValueError("duplicate legacy ranges; empty part identities unavailable")
        lo, hi = 0, total(n,k)
    else:
        first, stop = (0, parts) if part_range is None else part_range
        if not 0 <= first < stop <= parts:
            raise ValueError("part range must be a nonempty half-open interval within the plan")
        descriptors.sort(key=lambda row: row[0][4])
        for index, (h, _) in enumerate(descriptors, first):
            if h[4] != index or index >= stop:
                raise ValueError(f"expected unique part {index} in [{first},{stop}), found {h[4]}")
        if len(descriptors) != stop-first:
            raise ValueError(f"missing part {first+len(descriptors)}")
        lo = shard(total(n,k),parts,first)[0]
        hi = shard(total(n,k),parts,stop-1)[1]

    def validate_rows(stream):
        next_rank = lo
        for expected, path in descriptors:
            db = connect(path, readonly=True)
            try:
                db.execute("BEGIN")
                if header(db) != expected or expected[2] != next_rank:
                    raise ValueError(f"{path}: changed header, overlap or uncovered ranks at {next_rank}")
                for label, encoded in db.execute("SELECT rank,items FROM output ORDER BY seq"):
                    items = json.loads(encoded)
                    if not isinstance(items, list) or label != str(next_rank) or next_rank >= expected[3]:
                        raise ValueError(f"{path}: unexpected row at rank {next_rank}")
                    if rank(n,k,items) != next_rank:
                        raise ValueError(f"{path}: positions disagree with rank {next_rank}")
                    if stream is not None:
                        stream.write(json.dumps(dict(rank=label,items=items),separators=(",",":"))+"\n")
                    next_rank += 1
                if next_rank != expected[3]:
                    raise ValueError(f"{path}: missing row at rank {next_rank}")
            finally:
                db.close()
        if next_rank != hi:
            raise ValueError(f"missing final ranks [{next_rank},{hi})")

    if output is None:
        validate_rows(None)
    else:
        target = Path(output)
        if target.exists():
            raise ValueError("output already exists")
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=target.parent) as stream:
            validate_rows(stream)
            stream.flush()
            os.link(stream.name,target)
    return dict(order=ORDER, n=n, k=k, universe=identity, shards=len(paths),
                start=str(lo), stop=str(hi), rows=str(hi-lo))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cmds=cli.add_subparsers(dest="cmd", required=True)
    for name in ("count","rank","unrank","shard","init"):
        p=cmds.add_parser(name)
        p.add_argument("n",type=int)
        p.add_argument("k",type=int)
        if name=="rank":
            p.add_argument("items",nargs="*",type=int)
        if name=="unrank":
            p.add_argument("index",type=int)
        if name in ("shard","init"):
            p.add_argument("parts",type=int)
            p.add_argument("part",type=int)
        if name=="init":
            p.add_argument("db")
            p.add_argument("--universe", type=Path, help="ordered JSON list of unique string labels")
    for name in ("verify", "gather"):
        p=cmds.add_parser(name)
        if name=="gather":
            p.add_argument("output",type=Path,help="new JSONL file")
        p.add_argument("dbs",nargs="+",type=Path)
        p.add_argument("--part-range",nargs=2,type=int,metavar=("FIRST","STOP"))
        p.add_argument("--universe",type=Path,help="check expected ordered labels")
    for name in ("step","status","export"):
        p=cmds.add_parser(name)
        p.add_argument("db")
        if name=="step":
            p.add_argument("limit",type=int)
    a=cli.parse_args()
    try:
        if a.cmd=="count":
            result=str(total(a.n,a.k))
        elif a.cmd=="rank":
            result=str(rank(a.n,a.k,a.items))
        elif a.cmd=="unrank":
            result=unrank(a.n,a.k,a.index)
        elif a.cmd=="shard":
            lo,hi=shard(total(a.n,a.k),a.parts,a.part)
            result=dict(start=str(lo),stop=str(hi))
        elif a.cmd=="init":
            init(a.db,a.n,a.k,a.parts,a.part,a.universe)
            result=dict(created=a.db,order=ORDER)
        elif a.cmd in ("verify","gather"):
            result=collect(a.dbs,getattr(a,"output",None),a.part_range,a.universe)
        else:
            db=connect(a.db,readonly=a.cmd!="step")
            try:
                if a.cmd=="step":
                    result=step(db,a.limit)
                elif a.cmd=="status":
                    result=status(state(db))
                else:
                    state(db)
                    for index,items in db.execute("SELECT rank,items FROM output ORDER BY seq"):
                        print(json.dumps(dict(rank=index,items=json.loads(items))))
                    return
            finally:
                db.close()
        print(json.dumps(result))
    except (ValueError, OSError, sqlite3.Error) as e:
        cli.exit(2,f"choose-atlas: {e}\n")


if __name__=="__main__":
    main()
