"""可否证的同键实验。原型采用固定宽度行号，正式格式在 V1。"""
import sqlite3
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as root, sqlite3.connect(":memory:") as sql:
    left, right = (Path(root) / name for name in ["L", "R"])
    left.write_bytes(b"".join(struct.pack(">I", i) for i in range(31)))
    right.write_bytes(b"".join(struct.pack(">I", i) for i in range(37)))
    sql.executescript("create table l(k, i); create table r(k, i);")
    for n, table in [(31, "l"), (37, "r")]:
        sql.executemany(f"insert into {table} values(?,?)", [("hot", i) for i in range(n)])
    oracle = set(sql.execute("select l.i,r.i from l join r using(k)"))
    actual = []
    passes = 0
    with left.open("rb") as src:
        while chunk := src.read(5 * 4):
            passes += 1
            with right.open("rb") as probe:
                while row := probe.read(4):
                    for (i,) in struct.iter_unpack(">I", chunk):
                        actual.append((i, struct.unpack(">I", row)[0]))
    broken = {(30, j) for j in range(37)}
    assert set(actual) == oracle and len(actual) == len(oracle) == 1147
    assert broken != oracle
    print(f"left=31 right=37 chunk_rows=5 replay_scans={passes}")
    print(f"sqlite_pairs={len(oracle)} replay_pairs={len(actual)} overwrite_key_pairs={len(broken)}")
    print("exact_row_id_pair_multiset=PASS")
