"""V3 transport and V2 regression checks. Execute with python3 -B."""
import json
import os
from pathlib import Path
import runpy
import signal
import sys
import tempfile
import time

from verify import (ROOT, SEATS, available, call, clean_env, emit, private, rows,
                    siblings, verify_events, write_manifest)

SLEEP = [sys.executable, "-c", "import time; time.sleep(.2)"]


def actual_make(work):
    base = ["make", "--no-print-directory", "--jobserver-style=pipe", "-j2", "-f",
            "../tests/interop.mk"]
    write_manifest(work / "errors.jsonl", [SLEEP, ["./missing"], [sys.executable, "-c",
                   "raise SystemExit(23)"], SLEEP])
    res = call(base + ["errors"], cwd=work, env=clean_env(work))
    events = rows((work / "errors.events").read_text())
    results = rows((work / "errors.results").read_text())
    verify_events(events)
    assert res.returncode == 2 and "Error 1" in res.stderr and "jobserver" not in res.stderr.lower()
    assert results[-1]["counts"] == {"ok": 2, "failed": 1, "launch_error": 1}
    assert any(e["line"] == 2 and e["slot"] == "pipe" for e in events)
    emit("actual_make_error", command=base + ["errors"], stderr=res.stderr, results=results, events=events)

    # Nested runner receives the outer runner's original pipe descriptors.
    write_manifest(work / "inner", [SLEEP, SLEEP])
    write_manifest(work / "nested.jsonl", [SEATS + ["--events", "inner.events", "inner"]])
    res = call(base + ["nested"], cwd=work, env=clean_env(work))
    events = rows((work / "inner.events").read_text())
    verify_events(events)
    assert res.returncode == 0 and {e["slot"] for e in events} == {"implicit", "pipe"}
    emit("nested_handoff", command=base + ["nested"], inner_events=events)

    write_manifest(work / "disabled.jsonl", [SLEEP, SLEEP])
    res = call(base + ["disabled"], cwd=work, env=clean_env(work))
    events = rows((work / "disabled.events").read_text())
    assert res.returncode == 0 and all(e["slot"] == "local" for e in events)
    emit("no_recursive_prefix", command=base + ["disabled"], events=events)

    for flag in ("-n", "-t", "-q"):
        # A + recipe is invoked even with these flags. Its redirected stdout may exist.
        res = call(base + [flag, "nested"], cwd=work, env=clean_env(work))
        assert not (work / "nested.results").read_bytes()
        assert res.returncode == int(flag == "-q") and "File exists" not in res.stderr
        emit("recursive_make_mode", flag=flag, returncode=res.returncode, stderr=res.stderr)


def read_race():
    # Inject precisely the interleaving that defeats poll + plain blocking read.
    signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
    r, w = os.pipe()
    server = runpy.run_path(str(ROOT / "src/seats.py"))["InheritedPipe"](r, w)
    os.write(w, b"Z")
    poller = server.readable

    class PeerConsumes:
        def poll(self, timeout):
            result = poller.poll(timeout)
            assert result and os.read(r, 1) == b"Z"
            return result

    server.readable = PeerConsumes()
    start = time.monotonic()
    assert server.take() is None
    elapsed = time.monotonic() - start
    assert os.get_blocking(r)
    os.write(w, b"Z")
    server.readable = poller
    token = server.take()
    server.give(token)
    assert os.read(r, 1) == b"Z"
    server.close()
    emit("lost_readiness", elapsed_seconds=elapsed, original_hex=token.hex(), blocking=True)


def descriptor_validation(work):
    r, w = os.pipe()
    other_r, other_w = os.pipe()
    try:
        invalid = [f"{w},{r}", f"{r},{r}", "2,1", "10,x"]
        if sys.platform.startswith("linux"):
            invalid.append(f"{r},{other_w}")
        for auth in invalid:
            res = call(SEATS + ["-"], cwd=work, env=dict(clean_env(work),
                       MAKEFLAGS="--jobserver-auth=" + auth), pass_fds=(r, w, other_r, other_w),
                       input=json.dumps(SLEEP))
            assert res.returncode == 2 and not res.stdout
            emit("invalid_descriptors", auth=auth, error=res.stderr.strip())
        assert os.get_blocking(r) and os.get_blocking(w)
    finally:
        for fd in (r, w, other_r, other_w):
            os.close(fd)
    res = call([sys.executable, "-B", "../tests/verify_pipe.py", "--race"], cwd=work,
               env=clean_env(work))
    assert res.returncode == 0, res.stderr
    print(res.stdout.strip())


def v2_regression(work):
    env = clean_env(work)
    cmd = [sys.executable, "-c", "open('first-ran','w').close()"]
    for value, expected in (("📚", 0), (chr(0xd800), 2)):
        write_manifest(work / "args", [cmd, [sys.executable, "-c", "pass", value]])
        res = call(SEATS + ["args"], cwd=work, env=env)
        marker = work / "first-ran"
        assert res.returncode == expected and marker.exists() == (expected == 0)
        emit("v2_argv", value=value, status=res.returncode, earlier_task_ran=marker.exists(),
             stderr=res.stderr)
        marker.unlink(missing_ok=True)
    # Force the client's FIFO open beyond select()'s FD_SETSIZE.
    pool = work / "high.fifo"
    os.mkfifo(pool)
    r = os.open(pool, os.O_RDONLY | os.O_NONBLOCK)
    w = os.open(pool, os.O_WRONLY | os.O_NONBLOCK)
    dummies = []
    try:
        while not dummies or dummies[-1] <= 1026:
            dummies.append(os.open(os.devnull, os.O_RDONLY))
        write_manifest(work / "tasks", [SLEEP] * 3)
        os.write(w, b"Q")
        res = call(SEATS + ["tasks"], cwd=work, env=dict(env, MAKEFLAGS="--jobserver-auth=fifo:high.fifo"),
                   pass_fds=(r, w, *dummies))
        final = available(r)
        assert res.returncode == 0 and final == b"Q"
        emit("v2_high_fd", highest_inherited=dummies[-1], final_hex=final.hex(), results=rows(res.stdout))
    finally:
        for fd in (r, w, *dummies):
            os.close(fd)


if __name__ == "__main__":
    if sys.argv[1:] == ["--race"]:
        read_race()
    else:
        for fn in (lambda d: siblings(d, "pipe"), lambda d: private(d, style="pipe"),
                   lambda d: private(d, interrupt=True, style="pipe"),
                   lambda d: private(d, empty=True, style="pipe"), actual_make,
                   descriptor_validation, v2_regression):
            with tempfile.TemporaryDirectory(prefix=".seats-", dir=ROOT) as work:
                fn(Path(work))
