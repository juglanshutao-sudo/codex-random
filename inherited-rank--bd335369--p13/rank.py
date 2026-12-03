"""Compare two schedules and replay a self-contained record."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from explain import explain_request
from model import run
from script_io import read_json


def bundle(script):
    return {"format": "inherited-rank-1", "script": script,
            "off": run(script, False), "on": run(script, True)}


def encoded(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def save_record(record, script, destination):
    target = Path(destination).resolve()
    if target.is_dir():
        raise ValueError("record output must be a file")
    if target.exists() and target.samefile(script):
        raise ValueError("record output refers to the input scenario; choose another path")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=target.parent, encoding="utf-8",
                                         prefix=".rank-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded(record) + "\n")
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def summarize(record):
    print(record["script"]["title"])
    schedules = {}
    for mode in ("off", "on"):
        trace = record[mode]
        schedules[mode] = {t: f.get("job", ".") for f in trace["frames"]
                           if f["event"] in ("cpu", "idle") for t in range(f["t"], f["end"])}
        print(f"PI {mode}: {trace['status']} at {trace['time']}; finish={trace['finished']}")
        for block in trace["blocks"]:
            end = block["end"]
            print(f"  {block['job']} waits for {block['lock']} [{block['start']},"
                  f"{end if end is not None else 'open'})")
        for f in trace["frames"]:
            if f["event"] == "block":
                path = " ".join(f"{a}-[{lock}]->{b}" for a, lock, b in f["path"])
                print(f"  t={f['t']} {path}  actual={f['effective']}")
        if trace["status"] == "error":
            print("  " + trace["frames"][-1]["reason"])
    print("base", record["on"]["base"])
    print("tick    off      on")
    for t in sorted(schedules["on"].keys() | schedules["off"].keys()):
        print(f"{t:>4}    {schedules['off'].get(t, '—'):<8} {schedules['on'].get(t, '—')}")


def inspect_tick(record, t):
    print(record["script"]["title"], "t =", t)
    for mode in ("off", "on"):
        trace = record[mode]
        print(f"PI {mode} | base {trace['base']}")
        found = False
        for f in trace["frames"]:
            in_idle = f["event"] == "idle" and f["t"] < t < f["end"]
            if f["t"] != t and not in_idle:
                continue
            details = {k: v for k, v in f.items() if k not in
                       ("t", "event", "effective", "ready", "owner", "wait", "chains", "path")}
            print(f"  {f['event']} {details} | ready {f['ready']} | owner {f['owner']}"
                  f" | wait {f['wait']} | actual {f['effective']}")
            if f.get("chains"):
                print("    donor paths", f["chains"])
            found = True
        if not found:
            print(f"  no event; run ended at {trace['time']} ({trace['status']})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("compare")
    compare.add_argument("script")
    compare.add_argument("--save")
    replay = sub.add_parser("replay")
    replay.add_argument("record")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("record")
    inspect.add_argument("tick", type=int)
    explain = sub.add_parser("explain", help="account for one lock request across both schedules")
    explain.add_argument("record")
    explain.add_argument("job")
    explain.add_argument("lock")
    explain.add_argument("--occurrence", type=int, default=1)
    args = parser.parse_args()
    try:
        if args.command == "compare":
            record = bundle(read_json(args.script))
            if args.save:
                save_record(record, args.script, args.save)
            summarize(record)
        else:
            record = read_json(args.record)
            if not isinstance(record, dict) or "script" not in record:
                raise ValueError("missing replay script")
            actual = bundle(record["script"])
            if encoded(actual) != encoded(record):
                raise ValueError("record and rerun differ")
            if args.command == "explain":
                explain_request(actual, args.job, args.lock, args.occurrence)
                return
            if args.command == "inspect":
                if args.tick < 0:
                    raise ValueError("tick must be nonnegative")
                inspect_tick(actual, args.tick)
                return
            print("exact replay OK", *(f"{m}={actual[m]['status']}" for m in ("off", "on")))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
