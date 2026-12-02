"""Five bounded discovery checks. Run from any directory. No repository writes."""
import ctypes
import ctypes.util
import json
import sqlite3
import subprocess
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo


def grammar():
    # Independent span decomposition for E -> E + E | n.
    @lru_cache(None)
    def parses(tokens):
        if tokens == ("n",):
            return ("n",)
        return tuple(f"({a}+{b})" for index, token in enumerate(tokens) if token == "+"
                     for a in parses(tokens[:index]) for b in parses(tokens[index + 1:]))
    return {sentence: parses(tuple(sentence.split())) for sentence in ("n + n", "n + n + n")}


def sparse():
    def record(address, kind, payload):
        data = bytes([len(payload)]) + address.to_bytes(2, "big") + bytes([kind]) + payload
        return ":" + (data + bytes([(-sum(data)) % 256])).hex().upper()
    lines = [record(0, 4, b"\x00\x01"), record(0x0000, 0, b"AB"),
             record(0, 4, b"\x60\x00"), record(0x0010, 0, b"C"), record(0, 1, b"")]
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp, "original.hex")
        dest = Path(temp, "out.srec")
        source.write_text("\n".join(lines) + "\n")
        subprocess.run(["objcopy", "-I", "ihex", "-O", "srec", str(source), str(dest)], check=True)
        rows = [line for line in dest.read_text().splitlines() if line[:2] in ("S1", "S2", "S3")]
        damaged = lines.copy()
        damaged[1] = damaged[1][:-2] + "00"
        source.write_text("\n".join(damaged) + "\n")
        bad = subprocess.run(["objcopy", "-I", "ihex", "-O", "srec", str(source), str(dest)],
                             capture_output=True, text=True)
        return {"input": lines, "srecord_data": rows, "corrupt_checksum_exit": bad.returncode}


def timecode():
    name = ctypes.util.find_library("avutil")
    fn = ctypes.CDLL(name).av_timecode_adjust_ntsc_framenum2
    fn.argtypes = [ctypes.c_int, ctypes.c_int]
    fn.restype = ctypes.c_int
    boundary = [1799, 1800, 17981, 17982, 107892]
    def label(frame, nominal):
        n = fn(frame, nominal)
        return f"{n // (nominal * 3600):02}:{n // (nominal * 60) % 60:02}:{n // nominal % 60:02};{n % nominal:02}"
    return {"library": name, "29.97": [(n, label(n, 30)) for n in boundary],
            "59.94": [(n, label(n, 60)) for n in (3599, 3600, 35964)]}


def civil():
    cases = [("America/New_York", "2024-03-10T02:30"), ("America/New_York", "2024-11-03T01:30"),
             ("Australia/Lord_Howe", "2024-04-07T01:45"), ("Pacific/Apia", "2011-12-30T12:00"),
             ("Asia/Kathmandu", "2024-11-03T01:30")]
    output = []
    for zone, iso in cases:
        tz, local = ZoneInfo(zone), datetime.fromisoformat(iso)
        valid = set()
        for fold in (0, 1):
            utc = local.replace(tzinfo=tz, fold=fold).astimezone(timezone.utc)
            if utc.astimezone(tz).replace(tzinfo=None) == local:
                valid.add(utc.isoformat())
        output.append({"zone": zone, "local": iso, "utc": sorted(valid)})
    return output


def database():
    c = sqlite3.connect(":memory:")
    c.executescript("create table accounts(id integer primary key); create table visits(a integer,day integer);")
    c.executemany("insert into accounts values (?)", [(i,) for i in range(50)])
    c.executemany("insert into visits values (?,?)", [(i % 50, i // 50) for i in range(5000)])
    sql = "select count(*) from visits join accounts on accounts.id=visits.a where accounts.id=? and day between 8 and 12"
    def measure():
        ticks = 0
        def tick():
            nonlocal ticks
            ticks += 1
            return 0
        plan = [row[-1] for row in c.execute("explain query plan " + sql, (13,))]
        c.set_progress_handler(tick, 1)
        rows = c.execute(sql, (13,)).fetchall()
        c.set_progress_handler(None, 0)
        return {"plan": plan, "progress_callbacks_n1": ticks, "rows": rows}
    without = measure()
    c.execute("create index visit_day on visits(a, day)")
    return {"sqlite": sqlite3.sqlite_version, "unindexed": without, "indexed": measure()}


if __name__ == "__main__":
    print(json.dumps({name: func() for name, func in (("P13", grammar), ("P14", sparse),
                     ("P15", timecode), ("P16", civil), ("ALT", database))}, indent=2))
