#!/usr/bin/env python3
"""Exercise real Calc receive calls, recording the native boundary before validation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time


CATALOG = "47a0f0c1debd2cdef59e6efa63fc24d2a5097d9ee1560181f0c3ee8aa85560ab"
TEXT = "54a2a1abb6f2bdec95ef44bdd5e6c38f0e6c83cd0bd2745236cdcc6f62f3e3f1"
GENERAL = "a6046b265c23924fff2f95761ab71fa88ffe305ba088908ef2eca8ea1e013ba8"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def observe_host(args):
    """Forward the exact arguments and both native streams. Save a copy before cleanup."""
    destination = Path(os.environ["P06_MATRIX_TRACE"])
    started = time.monotonic_ns()
    with subprocess.Popen([os.environ["P06_REAL_SOFFICE"], *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        stdout, stderr = child.communicate()
    ended = time.monotonic_ns()
    outdir = Path(args[args.index("--outdir") + 1])
    source = Path(args[-1])
    suffix = args[args.index("--convert-to") + 1].split(":", 1)[0]
    product = outdir / (source.stem + "." + suffix)
    receipt = {
        "pid": child.pid, "start_ns": started, "end_ns": ended, "native_exit": child.returncode,
        "profile": next((arg.split("=", 1)[1] for arg in args if arg.startswith("-env:UserInstallation=")), ""),
        "outdir": str(outdir), "input": str(source), "output_bytes": None,
        "stdout": stdout.decode(errors="replace").strip(), "stderr": stderr.decode(errors="replace").strip(),
    }
    if product.is_file():
        copy = destination / f"{started}.{suffix}"
        shutil.copyfile(product, copy)
        receipt.update(output_bytes=copy.stat().st_size, output_sha256=sha(copy), capture=copy.name)
    save(destination / f"{started}.json", receipt)
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    return child.returncode


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.reader(source, strict=True))


def compare(original, returned):
    old, new = table(original), table(returned)
    if new[0] != old[0] or len(new) != 7 or any(len(row) != 20 for row in new):
        return {"dimensions_or_header_changed": True}
    return {"equal_fields": sum(a == b for oldrow, newrow in zip(old[1:], new[1:])
                                for a, b in zip(oldrow, newrow)),
            "reel_id": new[1][0], "pack_hi": new[1][4], "basis": new[1][10]}


def command(args, **kwargs):
    result = subprocess.run(args, text=True, errors="replace", capture_output=True, timeout=240, **kwargs)
    return {"exit": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def matrix(src, out, host, positive, text_sha, repeat):
    fixtures = src / "evidence/fdeep-r1/owner"
    documents = [fixtures / "catalog.csv", positive, fixtures / "general.xlsx"]
    hashes = [sha(path) for path in documents]
    if hashes != [CATALOG, text_sha, GENERAL]:
        raise ValueError(f"Fixture SHA-256 mismatch: {hashes}")
    bench = src / "examples/calc-bench.csv"
    version = command([host, "--version"])
    if version["exit"] or "LibreOffice" not in version["stdout"]:
        raise ValueError(f"LibreOffice version check failed: {version}")
    out.mkdir()
    observer = out / "observe-soffice"
    shutil.copyfile(__file__, observer)
    observer.chmod(0o700)
    report = {"host": version["stdout"], "executable": host, "runner_sha256": sha(Path(__file__)),
              "handoff_sha256": sha(src / "calc_handoff.py"), "ruler_sha256": sha(src / "ruler.py"),
              "fixtures": dict(zip(("catalog", "xlsx", "general_xlsx"), hashes)), "cases": []}

    def receive(name, layout, kind="valid", barrier=None):
        folder = out / name
        folder.mkdir()
        trace = folder / "trace"
        trace.mkdir()
        workbook_dir = folder
        if layout == "separate":
            workbook_dir = folder / "incoming"
            workbook_dir.mkdir()
        workbook = workbook_dir / ("work.xlsx" if layout == "different" else "catalog.xlsx")
        catalog, returned = folder / "catalog.csv", folder / "returned.csv"
        original_workbook = documents[2] if kind == "corrupt" else positive
        shutil.copyfile(original_workbook, workbook)
        shutil.copyfile(documents[0], catalog)
        if kind == "existing":
            returned.write_bytes(b"already there\n")
        env = dict(os.environ, SOFFICE=str(observer), P06_MATRIX_TRACE=str(trace), P06_REAL_SOFFICE=host)
        if barrier:
            barrier.wait(timeout=20)
        outcome = command([sys.executable, "-B", src / "calc_handoff.py", "receive",
                           workbook, catalog, returned], cwd=folder, env=env)
        calls = [json.loads(path.read_text()) for path in sorted(trace.glob("*.json"))]
        case = {"name": name, "layout": layout, "receive": outcome, "host_calls": calls,
                "input_hashes_unchanged": sha(catalog) == CATALOG and sha(workbook) == sha(original_workbook),
                "destination_exists": returned.exists()}
        completed = [call for call in calls if call["native_exit"] == 0 and call["output_bytes"]]
        if completed:
            raw = trace / completed[-1]["capture"]
            case["native_csv"] = compare(catalog, raw)
            case["original_verifier"] = command([sys.executable, "-B", src / "ruler.py",
                                                 "--verify", raw, "--against", bench])
        if kind == "valid":
            if returned.exists():
                case["returned_csv"] = compare(catalog, returned)
                case["published_equals_native"] = bool(completed) and sha(returned) == completed[-1]["output_sha256"]
            passed = (outcome["exit"] == 0 and len(completed) == 1 and calls[-1] == completed[0] and
                      case.get("returned_csv", {}).get("equal_fields") == 120 and case["published_equals_native"] and
                      case["original_verifier"]["exit"] == 0)
        elif kind == "corrupt":
            passed = (outcome["exit"] == 2 and not returned.exists() and len(completed) == 1 and
                      calls[-1] == completed[0] and case["native_csv"].get("equal_fields") == 106 and
                      case["original_verifier"]["exit"] == 2 and "('000123', '24')" in case["original_verifier"]["stderr"]
                      and "m_lo" in outcome["stderr"] and "DEMO-E" in outcome["stderr"])
        else:
            passed = (outcome["exit"] == 2 and not calls and returned.is_file() and
                      returned.read_bytes() == b"already there\n")
        case["passed"] = bool(passed and case["input_hashes_unchanged"])
        return case

    def record(case):
        report["cases"].append(case)
        save(out / "report.json", report)
        print(f"{case['name']}: receive={case['receive']['exit']} native calls={len(case['host_calls'])} "
              f"pass={case['passed']}", flush=True)

    for i in range(1, repeat + 1):
        for layout in ("different", "same", "separate"):
            record(receive(f"serial-{i}-{layout}", layout))
    report["pairs"] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(1, repeat + 1):
            gate = threading.Barrier(2)
            futures = [pool.submit(receive, f"pair-{i}-{layout}", layout, "valid", gate)
                       for layout in ("different", "same")]
            a, b = (future.result() for future in futures)
            overlap = any(max(x["start_ns"], y["start_ns"]) < min(x["end_ns"], y["end_ns"])
                          for x in a["host_calls"] for y in b["host_calls"])
            report["pairs"].append({"cases": [a["name"], b["name"]], "native_intervals_overlap": overlap})
            record(a)
            record(b)
    record(receive("general-converted-but-refused", "same", "corrupt"))
    record(receive("existing-destination", "same", "existing"))
    calls = [call for case in report["cases"] for call in case["host_calls"]]
    profiles = [call["profile"] for call in calls]
    destinations = [call["outdir"] for call in calls]
    report["unique_profiles_and_outdirs"] = (all(profiles) and len(set(profiles)) == len(calls)
                                              and len(set(destinations)) == len(calls))
    report["passed"] = (all(case["passed"] for case in report["cases"]) and report["unique_profiles_and_outdirs"]
                        and all(pair["native_intervals_overlap"] for pair in report["pairs"]))
    save(out / "report.json", report)
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="project root containing the version to execute")
    parser.add_argument("new_output_dir", type=Path)
    parser.add_argument("--workbook", type=Path, help="alternate positive workbook, paired with its SHA-256")
    parser.add_argument("--workbook-sha256")
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args()
    if bool(args.workbook) != bool(args.workbook_sha256) or args.repeat < 1:
        parser.error("supply both alternate workbook arguments, and at least one repetition")
    src = args.project.resolve()
    host = shutil.which(os.environ.get("SOFFICE", "soffice"))
    if not host:
        parser.error("soffice is unavailable")
    try:
        return matrix(src, args.new_output_dir.resolve(), str(Path(host).absolute()),
                      args.workbook or src / "evidence/fdeep-r1/owner/text.xlsx",
                      args.workbook_sha256 or TEXT, args.repeat)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"Matrix failed: {exc}\n")


if __name__ == "__main__":
    if "P06_MATRIX_TRACE" in os.environ:
        sys.exit(observe_host(sys.argv[1:]))
    sys.exit(main())
