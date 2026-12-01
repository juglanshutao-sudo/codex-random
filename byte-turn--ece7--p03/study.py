"""Frozen fixtures and per-trial raw artifacts for the Byte Turn study."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

from byte_turn import metrics, read_trace, replay, window, write_events


def scenarios():
    return ["backlog-ABC", "backlog-BCA", "backlog-CAB", "sparse", "equal", "idle"]


def trace_csv(case):
    target = io.StringIO()
    writer = csv.writer(target, lineterminator="\n")
    writer.writerow(["arrival","flow","bytes"])
    if case.startswith("backlog-") or case == "equal":
        order = "ABC" if case == "equal" else case.split("-")[1]
        sizes = {"A": 100, "B": 300, "C": 900}
        for f in order:
            for _ in range(512):
                writer.writerow([0, f, 900 if case == "equal" else sizes[f]])
    elif case == "sparse":
        for _ in range(512):
            writer.writerow([0, "bulk", 300])
        for t in (1,12001,24001,36001):
            writer.writerow([t, "probe", 80])
    elif case == "idle":
        writer.writerows([(10,"A",80),(200,"B",300),(1000,"C",900)])
    else:
        raise ValueError(f"unknown case {case}")
    return target.getvalue()


def ledger(run):
    stream = io.StringIO()
    write_events(stream, run)
    return stream.getvalue().encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def study(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    for case in scenarios():
        trace = trace_csv(case)
        (out/f"{case}.csv").write_bytes(trace.encode())
        packets = read_trace(io.StringIO(trace))
        for q in (None, 300, 900, 3600):
            run = replay(packets, q)
            name = "rr" if q is None else f"drr-{q}"
            data = ledger(run)
            logname = f"{case}.{name}.events.csv.gz"
            with (out/logname).open("wb") as raw:
                with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
                    gz.write(data)
            row = {"case":case, "policy":name, "trace_sha256":digest(trace.encode()),
                   "ledger":logname, "ledger_sha256_uncompressed":digest(data), **metrics(run)}
            row["max_wait"] = max(e.start-e.packet.arrival for e in run.events)
            if case.startswith("backlog-") or case == "equal":
                row["window"] = window(run, 36000)
            summary.append(row)
    rows = {(r["case"],r["policy"]): r for r in summary}
    def get(c, p, metric):
        return rows[c, p][metric]

    h1 = all(get(c, "drr-900", "window")["max_share_error"] <= 0.04
             and get(c, "rr", "window")["max_share_error"] >= 0.25
             for c in scenarios() if c.startswith("backlog-"))
    h2 = (get("sparse","drr-3600","probe_wait_ticks")[0] - get("sparse","rr","probe_wait_ticks")[0] >= 2700
          and get("sparse","drr-3600","finish") == get("sparse","rr","finish"))
    h3 = (get("equal","rr","ledger_sha256_uncompressed") == get("equal","drr-900","ledger_sha256_uncompressed")
          and all(r["max_wait"] == 0 for r in summary if r["case"] == "idle"))
    decisions = {"trials":len(summary), "H1":h1, "H2":h2, "H3":h3}
    for name, obj in [("trials",summary), ("decisions",decisions)]:
        (out/f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return decisions
