"""Exercise real Linux Calc queue timeout and recovery after the handoff CLI is killed."""
import argparse
import json
import os
from pathlib import Path
import select
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fdeep-r2"))
from matrix import CATALOG, command, compare, save, sha


REPORTED = "051d4e6c9adedb6d7af90f58b0595c107394c960eba24ca72ea172e89fb34045"


def process_state(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except FileNotFoundError:
        return None


def active(pid):
    return process_state(pid) not in (None, "Z", "X")


def find_holder(process, tmp):
    prefix = ("-env:UserInstallation=" + tmp.as_uri() + "/").encode()
    deadline = time.monotonic() + 90
    while process.poll() is None and time.monotonic() < deadline:
        found = {}
        for comm in Path("/proc").glob("[0-9]*/comm"):
            try:
                name = comm.read_text().strip()
                if name not in ("oosplash", "soffice.bin"):
                    continue
                argv = (comm.parent / "cmdline").read_bytes().split(b"\0")
                profile = next((arg.decode() for arg in argv if arg.startswith(prefix)), None)
                if profile:
                    found[name] = {"pid": int(comm.parent.name), "profile": profile}
            except (OSError, ValueError):
                continue
        if len(found) == 2:
            return found
        time.sleep(0.01)
    raise RuntimeError(f"Could not observe both real Calc processes for {tmp}")


def directory_fds(pid):
    records = []
    for link in Path(f"/proc/{pid}/fd").iterdir():
        try:
            target = os.readlink(link)
            info = link.stat()
            if target.startswith("/tmp/") and stat.S_ISDIR(info.st_mode):
                records.append({"fd": int(link.name), "path": target, "device": info.st_dev, "inode": info.st_ino})
        except FileNotFoundError:
            continue
    return records


def observe(args):
    # No extra waiter/lock holder: this process becomes the unmodified soffice launcher.
    out = Path(os.environ["P06_RELEASE_TRACE"])
    old = [int(pid) for pid in os.environ["P06_RELEASE_OLD_PIDS"].split(",")]
    stamp = time.monotonic_ns()
    save(out / f"launch-{stamp}.json", {"before_exec_ns": stamp, "pid": os.getpid(),
                                        "old_process_states": {str(pid): process_state(pid) for pid in old}})
    real = os.environ["P06_RELEASE_REAL"]
    os.execv(real, [real, *args])


def run(src, out):
    host = shutil.which(os.environ.get("SOFFICE", "soffice"))
    if not host or not sys.platform.startswith("linux") or not hasattr(os, "pidfd_open"):
        raise ValueError("This check requires a real Linux soffice, /proc and pidfd_open")
    version = command([host, "--version"])
    if version["exit"] or "LibreOffice" not in version["stdout"]:
        raise ValueError(f"Could not identify Calc host: {version}")
    out.mkdir()
    catalog, workbook = out / "catalog.csv", out / "catalog.xlsx"
    shutil.copyfile(src / "evidence/fdeep-r1/owner/catalog.csv", catalog)
    shutil.copyfile(src / "evidence/fdeep-r2/reported.xlsx", workbook)
    if sha(catalog) != CATALOG or sha(workbook) != REPORTED:
        raise ValueError("Fixture digest mismatch")
    observer = out / "observe"
    observer.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, "-B", str(Path(__file__).resolve()),
                                                        "--observe"]) + ' "$@"\n')
    observer.chmod(0o700)
    report = {"host": version["stdout"], "input_xlsx_sha256": REPORTED, "handoff_sha256": sha(src / "calc_handoff.py")}

    def launch(label, seconds, old=()):
        folder = out / label
        folder.mkdir()
        tmp = folder / "tmp"
        tmp.mkdir()
        env = dict(os.environ, SOFFICE=str(observer) if old else host, TMPDIR=str(tmp), P06_RELEASE_REAL=host,
                   P06_RELEASE_TRACE=str(folder), P06_RELEASE_OLD_PIDS=",".join(str(pid) for pid in old))
        argv = [sys.executable, "-B", src / "calc_handoff.py", "--queue-timeout", str(seconds),
                "receive", workbook, catalog, folder / "returned.csv"]
        with (folder / "stdout").open("w") as stdout, (folder / "stderr").open("w") as stderr:
            process = subprocess.Popen(argv, cwd=folder, stdout=stdout, stderr=stderr, env=env)
        report[label] = {"cli_pid": process.pid, "launched_ns": time.monotonic_ns(), "queue_seconds": seconds}
        return process

    def finish(label, process):
        folder = out / label
        report[label].update(exit=process.wait(timeout=160), ended_ns=time.monotonic_ns(),
                             stdout=(folder / "stdout").read_text().strip(), stderr=(folder / "stderr").read_text().strip(),
                             published=(folder / "returned.csv").exists(),
                             launches=[json.loads(file.read_text()) for file in sorted(folder.glob("launch-*.json"))])

    holder = launch("holder", 60)
    try:
        native = find_holder(holder, out / "holder/tmp")
        pids = [item["pid"] for item in native.values()]
        for item in native.values():
            item["tmp_directory_fds"] = directory_fds(item["pid"])
        lock = Path("/tmp") / f"archive-reel-ruler-calc-{os.geteuid()}"
        lock_info = lock.stat()
        report["queue_directory"] = {"path": str(lock), "device": lock_info.st_dev, "inode": lock_info.st_ino}
        inherited = any(fd["device"] == lock_info.st_dev and fd["inode"] == lock_info.st_ino
                        for item in native.values() for fd in item["tmp_directory_fds"])
        report["holder"]["native"] = native
        report["holder"]["native_observed_ns"] = time.monotonic_ns()
        timeout = launch("timeout", 0.5, pids)
        finish("timeout", timeout)
        if not all(active(pid) for pid in pids) or holder.poll() is not None:
            raise ValueError("Holder finished too early to exercise interruption")
        # Kernel pidfds signal actual process exit even after the CLI has died.
        poller = select.poll()
        descriptors = {}
        for name, item in native.items():
            fd = os.pidfd_open(item["pid"])
            descriptors[fd] = name
            poller.register(fd, select.POLLIN)
        ended = {}

        def watch_exits():
            while len(ended) < len(native):
                events = poller.poll(160000)
                if not events:
                    break
                stamp = time.monotonic_ns()
                for fd, _ in events:
                    ended[descriptors[fd]] = stamp
                    poller.unregister(fd)

        watcher = threading.Thread(target=watch_exits, daemon=True)
        watcher.start()
        try:
            holder.kill()  # Only the Python CLI created by this test.
            finish("holder", holder)
            report["holder"]["after_kill_states"] = {str(pid): process_state(pid) for pid in pids}
            successor = launch("successor", 60, pids)
            report["successor"]["old_native_after_cli_launch"] = process_state(native["soffice.bin"]["pid"])
            finish("successor", successor)
            watcher.join(timeout=5)
        finally:
            for fd in descriptors:
                os.close(fd)
        report["holder"]["pidfd_exit_ns"] = ended
        returned = out / "successor/returned.csv"
        if returned.exists():
            report["successor"]["csv"] = compare(catalog, returned)
            report["successor"]["verify"] = command([sys.executable, "-B", src / "ruler.py", "--verify", returned,
                                                    "--against", src / "examples/calc-bench.csv"])
        held, timed, next_case = (report[key] for key in ("holder", "timeout", "successor"))
        starts = next_case["launches"]
        report["passed"] = (inherited and held["exit"] == -signal.SIGKILL and not held["published"]
                            and all(s not in (None, "Z", "X") for s in held["after_kill_states"].values())
                            and timed["exit"] == 2 and not timed["launches"] and not timed["published"]
                            and 0.45 <= (timed["ended_ns"] - timed["launched_ns"]) / 1e9 < 5
                            and "超时" in timed["stderr"] and len(starts) == 1 and len(ended) == 2
                            and next_case["old_native_after_cli_launch"] not in (None, "Z", "X")
                            and next_case["launched_ns"] < ended["soffice.bin"]
                            and all(s in (None, "Z", "X") for s in starts[0]["old_process_states"].values())
                            and next_case["exit"] == 0 and next_case["csv"]["equal_fields"] == 120
                            and next_case["verify"]["exit"] == 0 and sha(catalog) == CATALOG and sha(workbook) == REPORTED)
    finally:
        if holder.poll() is None:
            holder.wait(timeout=160)
        save(out / "report.json", report)
    print(f"Timeout, interrupted owner, successful successor: passed={report['passed']} ({out / 'report.json'})")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--observe"]:
        observe(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("new_output_dir", type=Path)
    options = parser.parse_args()
    try:
        sys.exit(run(options.project.resolve(), options.new_output_dir.resolve()))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"Release replay failed: {exc}\n")
