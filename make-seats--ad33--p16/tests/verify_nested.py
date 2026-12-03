"""Exercise direct client trees with a distinct real token at every depth."""
from collections import Counter
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

from verify import ROOT, SEATS, available, clean_env, emit, rows, verify_events, write_manifest

SELF = [sys.executable, "-B", "../tests/verify_nested.py"]


def leaf(label, mode):
    if mode.startswith('stubborn'):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    fd = os.open("gate", os.O_RDONLY)
    Path(f"ready-{label}").write_text(str(os.getpid()))
    os.read(fd, 1)
    os.close(fd)
    if mode == "stubborn-fail":
        raise SystemExit(23)


def wait_for(work, target, runner):
    deadline = time.monotonic() + 6
    while len(list(work.glob("ready-*"))) < target:
        if time.monotonic() >= deadline or runner.poll() is not None:
            raise RuntimeError("nested leaf barrier failed")
        time.sleep(0.005)


def gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def tree(work, depth, signum, style, fail=False):
    initial = bytes.fromhex("00ff3751aa85")[:depth]
    env = clean_env(work)
    if style == "pipe":
        read_fd, write_fd = os.pipe()
        env["MAKEFLAGS"] = f"--jobserver-auth={read_fd},{write_fd}"
        inherited = (read_fd, write_fd)
    else:
        os.mkfifo(work / "fifo")
        read_fd = os.open(work / "fifo", os.O_RDONLY | os.O_NONBLOCK)
        write_fd = os.open(work / "fifo", os.O_WRONLY)
        env["MAKEFLAGS"] = "--jobserver-auth=fifo:fifo"
        inherited = ()
    os.write(write_fd, initial)
    os.mkfifo(work / "gate")
    gate = os.open(work / "gate", os.O_RDWR)
    for level in reversed(range(depth)):
        next_job = (SEATS + ["--events", f"events-{level+1}", f"tasks-{level+1}"]
                    if level+1 < depth else SELF + ["leaf", "last", "stubborn-fail" if fail else "stubborn"])
        write_manifest(work / f"tasks-{level}", [SELF + ["leaf", str(level), "normal"], next_job])
    proc = subprocess.Popen(SEATS + ["--events", "events-0", "tasks-0"], cwd=work,
                            env=env, pass_fds=inherited, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    try:
        wait_for(work, depth+1, proc)
        assert not available(read_fd)
        start = time.monotonic()
        if signum is None:
            os.write(gate, b"G" * (depth+1))
        else:
            proc.send_signal(signum)
        out, err = proc.communicate(timeout=5)
        elapsed = time.monotonic() - start
        assert proc.returncode == (int(fail) if signum is None else 128+signum), (out, err)
        final = available(read_fd)
        assert Counter(initial) == Counter(final)
        events = {}
        for level in range(depth):
            record = rows((work / f"events-{level}").read_text())
            verify_events(record)
            assert sum(1 for e in record if e["event"] == "release" and e["slot"] == style) == 1
            events[level] = record
        pids = [int(p.read_text()) for p in work.glob("ready-*")]
        assert all(gone(pid) for pid in pids)
        inner = rows(err)
        all_results = rows(out) + inner
        if fail:
            assert sum(row.get("returncode") == 23 for row in all_results) == 1
            assert sum(row.get("returncode") == 1 for row in all_results) == depth-1
        if signum is not None:
            assert sum(row.get("returncode") == -signal.SIGKILL for row in all_results) == 1
            assert sum(row.get("returncode") == 143 for row in all_results) == depth-1
        emit("nested_tree", style=style, depth=depth, signal=signum, injected_exit=23 if fail else None, elapsed_seconds=elapsed,
             before=initial.hex(), at_barrier="", after=final.hex(), leaf_pids_reaped=pids,
             outer=rows(out), nested=inner, events=events)
    finally:
        os.write(gate, b"G"*16)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        for fd in (read_fd, write_fd, gate):
            os.close(fd)


def stalled():
    # Simulate a registered direct client that stops cooperating before it owns a token.
    import runpy
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    runpy.run_path(SEATS[1])["announce_client"]()
    Path("ready-stalled").write_text(str(os.getpid()))
    signal.pause()


def hard_limit(work):
    write_manifest(work / "tasks", [SELF + ["stalled"]])
    p = subprocess.Popen(SEATS + ["tasks"], cwd=work, env=clean_env(work), stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    try:
        wait_for(work, 1, p)
        p.terminate()
        start = time.monotonic()
        out, err = p.communicate(timeout=4)
        elapsed = time.monotonic() - start
        assert p.returncode == 143 and not err and rows(out)[0]["returncode"] == -signal.SIGKILL
        assert 2.4 <= elapsed <= 4
        emit("unresponsive_registered_client", elapsed_seconds=elapsed, results=rows(out))
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=5)


if __name__ == "__main__":
    if sys.argv[1:2] == ["leaf"]:
        leaf(sys.argv[2], sys.argv[3])
    elif sys.argv[1:] == ["stalled"]:
        stalled()
    else:
        for style in ("pipe", "fifo"):
            for depth, action in ((2, None), (2, signal.SIGTERM), (4, signal.SIGHUP),
                                  (6, signal.SIGINT)):
                with tempfile.TemporaryDirectory(dir=ROOT) as folder:
                    tree(Path(folder), depth, action, style)
            with tempfile.TemporaryDirectory(dir=ROOT) as folder:
                tree(Path(folder), 3, None, style, fail=True)
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            hard_limit(Path(folder))
