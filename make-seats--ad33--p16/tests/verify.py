"""Run with Python 3 from any directory. Emit one JSON evidence record per case."""
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import platform
import select
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SEATS = [sys.executable, "../src/seats.py"]
LEAF = [sys.executable, "../tests/leaf.py"]


def rows(data):
    return [json.loads(line) for line in data.splitlines()]


def emit(case, **data):
    print(json.dumps(dict(case=case, **data)), flush=True)


def write_manifest(path, tasks):
    path.write_text("".join(json.dumps(task) + "\n" for task in tasks))


def call(args, **kwargs):
    return subprocess.run(args, capture_output=True, text=True, timeout=12, **kwargs)


def clean_env(work):
    env = os.environ.copy()
    for key in ("MAKEFLAGS", "MFLAGS", "GNUMAKEFLAGS", "MAKELEVEL", "MAKE_TMPDIR"):
        env.pop(key, None)
    return dict(env, TMPDIR=str(work), PYTHONDONTWRITEBYTECODE="1")


def verify_events(events):
    held = {}
    for row in events:
        key = row["line"]
        seat = (row["slot"], row.get("hex"))
        if row["event"] == "acquire":
            assert key not in held
            if seat[0] == "implicit":
                assert seat not in held.values() and seat[1] is None
            held[key] = seat
        elif row["event"] == "release":
            assert held.pop(key) == seat
        else:
            assert row["event"] == "start" and held[key] == seat
    assert not held


def siblings(work, style="fifo"):
    for name in ("alpha", "beta"):
        write_manifest(work / (name + ".jsonl"), [LEAF + [name]] * 8)
    args = ["make", "--no-print-directory", f"--jobserver-style={style}", "-j3",
            "-f", "../tests/Makefile", "both"]
    run = call(args, cwd=work, env=clean_env(work))
    assert run.returncode == 0 and not run.stderr, (run.returncode, run.stderr)
    trace = rows((work / "leaves.jsonl").read_text())
    assert len(trace) == 32 and max(x["live"] for x in trace) == 3 and trace[-1]["live"] == 0
    groups = {x["group"] for x in trace[:3]}
    assert groups == {"alpha", "beta"}, trace[:3]
    eventsets = {}
    for name in sorted(groups):
        results = rows((work / (name + ".results")).read_text())
        assert results[-1]["counts"] == {"ok": 8}
        eventsets[name] = rows((work / (name + ".events")).read_text())
        verify_events(eventsets[name])
    assert any(e["slot"] == style for events in eventsets.values() for e in events)
    emit("siblings", style=style, command=args, observed_peak=3, independently_measured=trace, events=eventsets)


def available(fd):
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    if not poller.poll(0):
        return b""
    try:
        return os.read(fd, 4096)
    except BlockingIOError:
        return b""


def private(work, interrupt=False, empty=False, style="fifo"):
    initial = b"" if empty else bytes.fromhex("00ff37")
    pipe = work / "token pool"
    inherited = ()
    if style == "fifo":
        os.mkfifo(pipe)
        read_fd = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK)
        write_fd = os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
        auth = r"fifo:token\ pool"
    else:
        read_fd, write_fd = os.pipe()
        inherited = (read_fd, write_fd)
        auth = f"{read_fd},{write_fd}"
    def flags():
        return [fcntl.fcntl(fd, fcntl.F_GETFL) for fd in (read_fd, write_fd)]
    before_flags = flags()
    os.write(write_fd, initial)
    os.mkfifo(work / "control.pipe")
    gate = os.open(work / "control.pipe", os.O_RDWR | os.O_NONBLOCK)
    env = clean_env(work)
    env["MAKEFLAGS"] = f"-j4 --jobserver-auth=fifo:obsolete --jobserver-auth={auth} -- VAR=--jobserver-auth=no"
    control = LEAF + ["control"]
    missing = ["./absent-test-program"]
    bad = [sys.executable, "-c", "raise SystemExit(23)"]
    tasks = [[sys.executable, "-c", "pass"]] * 5 if empty else [
        control, missing, bad, control, control, control]
    if interrupt:
        tasks.append(control)
    write_manifest(work / "tasks", tasks)
    p = subprocess.Popen(SEATS + ["--events", "events", "tasks"], cwd=work, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, pass_fds=inherited)
    try:
        mid = b""
        if not empty:
            deadline = time.monotonic() + 6
            while len(list(work.glob("leaf.*.ready"))) != 4:
                if time.monotonic() > deadline or p.poll() is not None:
                    raise RuntimeError("four-leaf control barrier timed out")
                time.sleep(0.01)
            assert flags() == before_flags
            mid = available(read_fd)
            assert not mid
            if interrupt:
                p.send_signal(signal.SIGTERM)
            else:
                os.write(gate, b"GGGG")
        out, err = p.communicate(timeout=7)
        results = rows(out)
        expected = 0 if empty else (143 if interrupt else 1)
        assert p.returncode == expected and not err, (p.returncode, err, out)
        assert len(results) == len(tasks) + 1
        byline = {row["line"]: row for row in results[:-1]}
        if not empty:
            assert byline[2]["status"] == "launch_error" and byline[3]["returncode"] == 23
        if interrupt:
            assert byline[7]["status"] == "skipped"
            assert all(byline[i]["returncode"] == -signal.SIGTERM for i in (1, 4, 5, 6))
        final = available(read_fd)
        assert Counter(final) == Counter(initial)
        events = rows((work / "events").read_text())
        verify_events(events)
        if empty:
            assert all(row["slot"] == "implicit" for row in events)
        else:
            assert next(row for row in events if row["line"] == 2)["slot"] == style
        case = "empty_pool" if empty else ("term" if interrupt else "launch_failure")
        assert flags() == before_flags
        emit(case, style=style, initial_fd_flags=before_flags, final_fd_flags=flags(), before_hex=initial.hex(), at_barrier_hex=mid.hex() if not empty else None,
             after_hex=final.hex(), results=results, events=events)
    finally:
        if p.poll() is None:
            os.write(gate, b"G" * 16)
            p.terminate()
            p.wait(timeout=4)
        for fd in (gate, read_fd, write_fd):
            os.close(fd)


def cli(work):
    env = clean_env(work)
    cmd = [sys.executable, "-c", "import sys; print(sys.argv[1])", "literal $HOME ; &"]
    write_manifest(work / "tasks", [cmd, cmd])
    run = call(SEATS + ["--jobs", "2", "tasks"], env=env, cwd=work)
    assert run.returncode == 0 and run.stderr.splitlines() == [cmd[-1]] * 2
    assert rows(run.stdout)[-1]["counts"] == {"ok": 2}
    samples = []
    for label, flags, data, options in (
        ("invalid_late_row", "", json.dumps(cmd) + "\n{", []),
        ("invalid_argv", "", '[""]', []),
        ("closed_pipe_descriptors", "--jobserver-auth=3,4", json.dumps(cmd), []),
        ("unavailable_fifo", "--jobserver-auth=fifo:missing", "", []),
        ("regular_file", "--jobserver-auth=fifo:tasks", "", []),
        ("conflicting_jobs", "--jobserver-auth=fifo:none", "", ["--jobs", "2"]),
    ):
        r = call(SEATS + options + ["-"], env=dict(env, MAKEFLAGS=flags), cwd=work, input=data)
        assert r.returncode == 2 and not r.stdout and cmd[-1] not in r.stderr
        samples.append(dict(label=label, code=r.returncode, diagnostic=r.stderr.strip().splitlines()[-1]))
    empty = call(SEATS + ["-"], env=env, cwd=work, input="")
    assert empty.returncode == 0 and rows(empty.stdout)[0]["total"] == 0
    emit("cli", standalone=rows(run.stdout), invalid=samples, empty=rows(empty.stdout))


if __name__ == "__main__":
    emit("environment", python=platform.python_version(), system=platform.system(),
         make=call(["make", "--version"]).stdout.splitlines()[0])
    for scenario in (siblings, private, lambda d: private(d, interrupt=True),
                     lambda d: private(d, empty=True), cli):
        with tempfile.TemporaryDirectory(prefix=".seats-", dir=ROOT) as directory:
            scenario(Path(directory))
