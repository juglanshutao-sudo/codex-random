"""Exercise missing native outputs and completed but invalid data in real Calc."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

from matrix import CATALOG, GENERAL, command, compare, observe_host, save, sha


REPORTED = "051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045"


def observe(args):
    trace = Path(os.environ["P06_MATRIX_TRACE"])
    attempt = 1 + len(list(trace.glob("*.json")))
    mode = os.environ["P06_FAULT_MODE"]
    if mode == "init-only-once":
        if attempt == 1:
            # Actual Calc option: exit normally after startup, without loading a document.
            return observe_host(["--terminate_after_init", *args])
        return observe_host(args)
    if mode == "general" or (mode == "once" and attempt > 1):
        return observe_host(args)
    outdir = Path(args[args.index("--outdir") + 1]).resolve()
    private = Path(os.environ["TMPDIR"]).resolve()
    if private not in outdir.parents or any(outdir.iterdir()):
        raise RuntimeError("Expected an empty staging directory inside this test's TMPDIR")
    outdir.chmod(0o500)
    try:
        probe = outdir / "permission-probe"
        try:
            probe.touch(exist_ok=False)
        except PermissionError:
            (trace / f"denied-{attempt}").touch()
        else:
            probe.unlink()
            raise RuntimeError("Permission fault unavailable: test process can still write")
        return observe_host(args)
    finally:
        outdir.chmod(0o700)


def run(src, out, host):
    fixtures = src / "evidence/fdeep-r1/owner"
    inputs = [fixtures / "catalog.csv", Path(__file__).with_name("reported.xlsx"), fixtures / "general.xlsx"]
    if [sha(p) for p in inputs] != [CATALOG, REPORTED, GENERAL]:
        raise ValueError("Fixture digest mismatch")
    out.mkdir()
    observer = out / "observe-soffice"
    observer.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, "-B", str(Path(__file__).resolve()),
                                                         "--observe"]) + ' "$@"\n')
    observer.chmod(0o700)
    version = command([host, "--version"])
    if version["exit"] or "LibreOffice" not in version["stdout"]:
        raise ValueError(f"Unexpected host: {version}")
    report = {"test": "Controlled native missing-output cases; original cause not inferred", "host": version["stdout"],
              "ruler_sha256": sha(src / "ruler.py"), "handoff_sha256": sha(src / "calc_handoff.py"),
              "cases": []}
    for mode in ("once", "init-only-once", "always", "general"):
        folder = out / mode
        tmp, trace = folder / "tmp", folder / "trace"
        tmp.mkdir(parents=True)
        trace.mkdir()
        workbook, catalog, returned = (folder / name for name in ("catalog.xlsx", "catalog.csv", "returned.csv"))
        source_xlsx = inputs[2] if mode == "general" else inputs[1]
        shutil.copyfile(source_xlsx, workbook)
        shutil.copyfile(inputs[0], catalog)
        env = dict(os.environ, SOFFICE=str(observer), TMPDIR=str(tmp), P06_MATRIX_TRACE=str(trace),
                   P06_REAL_SOFFICE=host, P06_FAULT_MODE=mode)
        result = command([sys.executable, "-B", src / "calc_handoff.py", "receive", workbook, catalog, returned],
                         cwd=folder, env=env)
        calls = [json.loads(p.read_text()) for p in sorted(trace.glob("*.json"))]
        denied = [(trace / f"denied-{i}").exists() for i in range(1, len(calls) + 1)]
        for call, denied_by_probe in zip(calls, denied):
            call["write_denial_probed"] = denied_by_probe
        case = {"mode": mode, "receive": result, "host_calls": calls, "published": returned.exists(),
                "catalog_sha256": sha(catalog), "workbook_sha256": sha(workbook)}
        completed = [c for c in calls if c["native_exit"] == 0 and c["output_bytes"]]
        final_fields = None
        if completed:
            raw = trace / completed[-1]["capture"]
            final_fields = compare(catalog, raw)
            case["raw_csv"] = final_fields
            case["original_verifier"] = command([sys.executable, "-B", src / "ruler.py", "--verify", raw,
                                                 "--against", src / "examples/calc-bench.csv"])
        if mode in ("once", "init-only-once"):
            expected_denied = [mode == "once", False]
            passed = (denied == expected_denied and (mode == "once" or calls[0]["native_exit"] == 0)
                      and calls[0]["output_bytes"] is None and
                      completed == calls[1:] and result["exit"] == 0 and returned.is_file() and
                      sha(returned) == completed[0]["output_sha256"] and final_fields["equal_fields"] == 120
                      and case["original_verifier"]["exit"] == 0)
        elif mode == "always":
            passed = (denied == [True, True] and all(c["output_bytes"] is None for c in calls)
                      and result["exit"] == 2 and not returned.exists())
        else:
            passed = (denied == [False] and completed == calls and result["exit"] == 2 and not returned.exists()
                      and final_fields["equal_fields"] == 106 and "m_lo" in result["stderr"]
                      and case["original_verifier"]["exit"] == 2
                      and "('000123', '24')" in case["original_verifier"]["stderr"])
        case["fresh_profiles_and_outdirs"] = (all(c["profile"] for c in calls)
                                              and all(len({c[k] for c in calls}) == len(calls)
                                                      for k in ("profile", "outdir")))
        case["passed"] = (passed and case["fresh_profiles_and_outdirs"] and case["catalog_sha256"] == CATALOG
                          and case["workbook_sha256"] == sha(source_xlsx))
        report["cases"].append(case)
        save(out / "report.json", report)
        print(f"{mode}: receive={result['exit']} native calls={len(calls)} pass={case['passed']}", flush=True)
    report["passed"] = all(c["passed"] for c in report["cases"])
    save(out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--observe"]:
        sys.exit(observe(sys.argv[2:]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("new_output_dir", type=Path)
    args = parser.parse_args()
    host = shutil.which(os.environ.get("SOFFICE", "soffice"))
    if not host or os.name != "posix" or os.geteuid() == 0:
        parser.error("The real-soffice write-denial probe requires POSIX and a non-root user")
    try:
        sys.exit(run(args.project.resolve(), args.new_output_dir.resolve(), host))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"Probe failed: {exc}\n")
