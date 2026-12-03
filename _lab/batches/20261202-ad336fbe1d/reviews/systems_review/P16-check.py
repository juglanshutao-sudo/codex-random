"""Benign FIFO dispatch under low/high FD pressure plus manifest validation."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
seats = [sys.executable, "-B", str(project / "src" / "seats.py")]
env = {k:v for k,v in os.environ.items() if k not in ("MAKEFLAGS","MAKELEVEL","MFLAGS","GNUMAKEFLAGS")}

def manifest(commands):
    return "".join(json.dumps(c) + "\n" for c in commands)

def dispatch(tmp, high):
    tmp.mkdir()
    fifo = tmp / "tokens"
    os.mkfifo(fifo)
    # Occupy every descriptor starting at 3. Keep the pool FD across exec as well.
    pool = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
    reserved = [pool]
    try:
        if high:
            limit = resource.getrlimit(resource.RLIMIT_NOFILE)[0]
            if limit != resource.RLIM_INFINITY and limit < 1050:
                print("skipped high-FD case: soft descriptor limit", limit)
                return
            while reserved[-1] < 1026:
                reserved.append(os.open(os.devnull, os.O_RDONLY))
        os.write(pool, b"Q")
        events = tmp / "events"
        commands = [[sys.executable, "-c", "import time;time.sleep(.30)"]] * 3
        result = subprocess.run(seats + ["--events", str(events), "-"],
                    env=dict(env, MAKEFLAGS="--jobserver-auth=fifo:"+str(fifo)),
                    pass_fds=reserved, input=manifest(commands), capture_output=True, text=True, timeout=5)
        print("highest inherited fd", max(reserved), "exit", result.returncode,
              "initial token=51 final tokens="+os.read(pool,8).hex())
        print("stdout", result.stdout, "stderr", result.stderr)
        print("events", events.read_text())
    finally:
        for fd in reserved:
            os.close(fd)

def preflight(tmp, token):
    marker = tmp / "earlier-task-ran"
    commands = [[sys.executable, "-c", "from pathlib import Path; import sys; Path(sys.argv[1]).touch()", str(marker)],
                [sys.executable, "-c", "import sys; print(sys.argv[1])", token]]
    result = subprocess.run(seats + ["-"], env=env, input=manifest(commands), capture_output=True, text=True)
    print("argv case", ascii(token), "exit", result.returncode, "earlier-task-ran", marker.exists())
    print("stdout", result.stdout, "stderr", repr(result.stderr))
    if marker.exists():
        marker.unlink()

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    dispatch(tmp / "low", False)
    dispatch(tmp / "high", True)
    preflight(tmp, "\U0001f4da")
    preflight(tmp, chr(0xd800))
