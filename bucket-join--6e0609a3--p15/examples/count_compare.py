"""用同一份数据比较传入的一个或多个连接器，仅生成 SQLite 计数。"""
from pathlib import Path
import argparse
import json
import sqlite3
import struct
import subprocess
import tempfile


def write_table(path, rows):
    with path.open("wb") as file:
        for key, payload in rows:
            tag = b"\x02" + key.encode()
            body = struct.pack(">I", len(tag)) + tag + payload.encode()
            file.write(struct.pack(">I", len(body)) + body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executables", nargs="+")
    args = parser.parse_args()
    left = [("热键", f"left {i}") for i in range(1801)]
    right = [("热键", f"right {i}") for i in range(2003)]
    with tempfile.TemporaryDirectory() as scratch, sqlite3.connect(":memory:") as db:
        db.executescript("create table l(k,p); create table r(k,p);")
        db.executemany("insert into l values(?,?)", left)
        db.executemany("insert into r values(?,?)", right)
        expected, = db.execute("select count(*) from l join r using(k)").fetchone()
        print("sqlite_count", expected)
        directory = Path(scratch)
        lfile, rfile = directory/"l", directory/"r"
        write_table(lfile,left)
        write_table(rfile,right)
        for exe in args.executables:
            output = subprocess.check_output([exe,lfile,rfile,"--tmp",directory,"--record-max","88",
                                              "--budget","480","--fanout","3"], text=True)
            report = json.loads(output)
            assert report["pairs"] == expected
            assert report["managed_peak_used_bytes"] <= 480
            assert sorted(p.name for p in directory.iterdir()) == ["l","r"]
            print(exe, output.strip())


if __name__ == "__main__":
    main()
