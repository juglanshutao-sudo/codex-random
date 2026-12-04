"""Run overlapping P06 CLIs against real Calc; exit 1 if the queue contract fails."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

R2 = Path(__file__).resolve().parents[1] / "fdeep-r2"
sys.path.insert(0, str(R2))
from matrix import CATALOG, GENERAL, command, compare, save, sha


REPORTED = "051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045"


def tweak_decimal(source, output):
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(output, "w") as edited:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "xl/sharedStrings.xml":
                if data.count(b">6.40<") != 1:
                    raise ValueError("Expected one 6.40 shared string")
                data = data.replace(b">6.40<", b">6.4<")
            edited.writestr(entry, data)


def run(src, out, host, pair_only):
    fixtures = src / "evidence/fdeep-r1/owner"
    bench = src / "examples/calc-bench.csv"
    out.mkdir()
    catalog, book, alias = (out / name for name in ("catalog.csv", "catalog.xlsx", "work.xlsx"))
    shutil.copyfile(fixtures / "catalog.csv", catalog)
    shutil.copyfile(src / "evidence/fdeep-r2/reported.xlsx", book)
    shutil.copyfile(book, alias)
    if (sha(catalog), sha(book), sha(fixtures / "general.xlsx")) != (CATALOG, REPORTED, GENERAL):
        raise ValueError("Fixture digest mismatch")
    observer = out / "observe-soffice"
    shutil.copyfile(R2 / "matrix.py", observer)
    observer.chmod(0o700)
    report = {"host": command([host, "--version"])["stdout"], "book_sha256": sha(book),
              "handoff_sha256": sha(src / "calc_handoff.py"), "calls": {}, "groups": {},
              "checks": {}}
    if "LibreOffice" not in report["host"]:
        raise ValueError("LibreOffice version unavailable")

    def check(name, ok):
        report["checks"][name] = bool(ok)
        save(out / "report.json", report)
        print(f"{name}: {bool(ok)}", flush=True)

    def finish(proc, receipt, trace):
        stdout, stderr = proc.communicate(timeout=240)
        receipt.update(end_ns=time.monotonic_ns(), exit=proc.returncode, stdout=stdout.strip(),
                       stderr=stderr.strip(), native=[json.loads(p.read_text())
                                                      for p in sorted(trace.glob("*.json"))])

    def launch(group, requests):
        procs = []
        for name, args in requests:
            case = out / name
            tmp, trace = case / "tmp", case / "trace"
            tmp.mkdir(parents=True)
            trace.mkdir()
            env = dict(os.environ, TMPDIR=str(tmp), SOFFICE=str(observer),
                       P06_MATRIX_TRACE=str(trace), P06_REAL_SOFFICE=host)
            argv = [str(arg) for arg in args]
            start = time.monotonic_ns()
            proc = subprocess.Popen([sys.executable, "-B", src / "calc_handoff.py", *argv],
                                    cwd=case, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True)
            receipt = {"pid": proc.pid, "start_ns": start, "args": argv, "tmpdir": str(tmp)}
            report["calls"][name] = receipt
            procs.append((proc, receipt, trace))
        # Both Popen calls have returned; neither command was waited on or gated.
        simultaneously_alive = all(proc.poll() is None for proc, _, _ in procs)
        sampled = time.monotonic_ns()
        with ThreadPoolExecutor(max_workers=len(procs)) as pool:
            futures = [pool.submit(finish, *job) for job in procs]
            for future in futures:
                future.result()
        calls = sorted((call for _, rec, _ in procs for call in rec["native"]),
                       key=lambda call: call["start_ns"])
        gaps = [b["start_ns"] - a["end_ns"] for a, b in zip(calls, calls[1:])]
        if len(procs) > 1:
            report["groups"][group] = {"both_cli_alive": simultaneously_alive,
                                       "sample_ns": sampled, "native_gaps_ns": gaps}
            check(group + "_queue", simultaneously_alive and all(gap >= 0 for gap in gaps))

    def exported(name, original, measurements):
        r = report["calls"][name]
        csv_calls = [c for c in r["native"] if c["native_exit"] == 0
                     and c.get("capture", "").endswith(".csv")]
        if len(csv_calls) != 1:
            return None
        raw = out / name / "trace" / csv_calls[0]["capture"]
        r["raw_csv"] = compare(original, raw)
        r["verify"] = command([sys.executable, "-B", src / "ruler.py",
                               "--verify", raw, "--against", measurements])
        return sha(raw)

    def valid(name, output, original=catalog, measurements=bench):
        r = report["calls"][name]
        raw_sha = exported(name, original, measurements)
        ok = (r["exit"] == 0 and output.is_file() and raw_sha == sha(output)
              and r["raw_csv"].get("equal_fields") == 120 and r["verify"]["exit"] == 0)
        check(name + "_valid", ok)
        return raw_sha if ok else None

    def receive(name, source, original, output):
        return name, ["receive", source, original, output]

    left, right = out / "a.csv", out / "b.csv"
    launch("pair", [receive("a", book, catalog, left), receive("b", alias, catalog, right)])
    a_sha, b_sha = valid("a", left), valid("b", right)
    check("pair_identical", a_sha is not None and a_sha == b_sha)

    if not pair_only:
        serial = out / "serial.csv"
        launch("serial", [receive("serial-run", book, catalog, serial)])
        serial_sha = valid("serial-run", serial)
        check("matches_serial", serial_sha is not None and a_sha == b_sha == serial_sha)

        # A second valid reel ID makes a silent overwrite distinguishable by bytes.
        alt_catalog, alt_bench = out / "other.csv", out / "other-bench.csv"
        for source, target in ((catalog, alt_catalog), (bench, alt_bench)):
            target.write_bytes(source.read_bytes().replace(b"000123", b"000124"))
        alt_book, mixed_csv = out / "other.xlsx", out / "mixed.csv"
        launch("mixed", [("pack", ["pack", alt_catalog, alt_book]),
                         receive("mixed-receive", book, catalog, mixed_csv)])
        alt_sha = exported("pack", alt_catalog, alt_bench)
        pack = report["calls"]["pack"]
        check("pack_valid", pack["exit"] == 0 and alt_book.is_file() and alt_sha
              and alt_sha != serial_sha and pack["raw_csv"].get("equal_fields") == 120
              and pack["verify"]["exit"] == 0)
        check("mixed_matches_serial", valid("mixed-receive", mixed_csv) == serial_sha and bool(serial_sha))

        shared = out / "competing.csv"
        launch("competing", [receive("race-original", book, catalog, shared),
                             receive("race-other", alt_book, alt_catalog, shared)])
        racers = {"race-original": serial_sha, "race-other": alt_sha}
        winners = [name for name in racers if report["calls"][name]["exit"] == 0]
        check("one_publication", sorted(report["calls"][n]["exit"] for n in racers) == [0, 2]
              and len(winners) == 1 and shared.is_file() and sha(shared) == racers[winners[0]])

        altered = out / "single.xlsx"
        tweak_decimal(book, altered)
        for name, source, equal, field in (("single", altered, 119, "pack_hi"),
                                          ("general", fixtures / "general.xlsx", 106, "m_lo")):
            dest = out / (name + ".csv")
            launch(name, [receive(name + "-run", source, catalog, dest)])
            rec = report["calls"][name + "-run"]
            raw_sha = exported(name + "-run", catalog, bench)
            check(name + "_rejected", raw_sha and len(rec["native"]) == 1 and rec["exit"] == 2
                  and not dest.exists() and field in rec["stderr"]
                  and rec["raw_csv"].get("equal_fields") == equal and rec["verify"]["exit"] == 2)

    calls = [c for r in report["calls"].values() for c in r["native"]]
    check("fresh_native_paths", all(c["profile"] for c in calls)
          and all(len({c[key] for c in calls}) == len(calls) for key in ("profile", "outdir")))
    check("immutable_inputs", sha(book) == sha(alias) == REPORTED and sha(catalog) == CATALOG)
    report["passed"] = all(report["checks"].values())
    save(out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("new_output_dir", type=Path)
    parser.add_argument("--pair-only", action="store_true")
    args = parser.parse_args()
    host = shutil.which(os.environ.get("SOFFICE", "soffice"))
    if not host:
        parser.error("soffice unavailable")
    sys.exit(run(args.project.resolve(), args.new_output_dir.resolve(), host, args.pair_only))
