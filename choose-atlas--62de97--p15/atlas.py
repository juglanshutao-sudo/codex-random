"""Lexicographic k-combinations and transactional resumable shard enumeration."""
import argparse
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


def init(path, n, k, parts, part):
    lo, hi = shard(total(n, k), parts, part)
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".choose-") as temp:
        db = sqlite3.connect(temp.name)
        try:
            with db:
                db.execute("CREATE TABLE job (id INTEGER PRIMARY KEY CHECK(id=1), ordering TEXT, n TEXT, k TEXT, lo TEXT, hi TEXT, cursor TEXT)")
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
            init(a.db,a.n,a.k,a.parts,a.part)
            result=dict(created=a.db,order=ORDER)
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
