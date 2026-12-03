"""Small protocol experiment for exactly one make -j2 recipe."""
import json
import os
import signal
import stat
import subprocess
import sys

auth = [f for f in os.environ["MAKEFLAGS"].split() if f.startswith("--jobserver-auth=")][-1]
kind, path = auth.removeprefix("--jobserver-auth=").split(":", 1)
assert kind == "fifo"
read_fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
write_fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
assert stat.S_ISFIFO(os.fstat(read_fd).st_mode)
gate_r, gate_w = os.pipe()
ready_r, ready_w = os.pipe()


def worker():
    return subprocess.Popen([sys.executable, "-c",
        "import os,sys; a,b=map(int,sys.argv[1:]); os.write(b,b'R'); os.read(a,1)",
        str(gate_r), str(ready_w)], pass_fds=(gate_r, ready_w))


signal.alarm(8)
first = worker()
assert os.read(ready_r, 1) == b"R"
token = os.read(read_fd, 1)
assert len(token) == 1
try:
    second = worker()
    assert os.read(ready_r, 1) == b"R"
    assert first.poll() is None and second.poll() is None
    os.write(gate_w, b"GG")
    assert first.wait() == second.wait() == 0
finally:
    assert os.write(write_fd, token) == 1
print(json.dumps({"makeflags": os.environ["MAKEFLAGS"], "slot_types": ["implicit", "fifo"],
    "active_at_barrier": 2, "acquired_hex": token.hex(), "returned_hex": token.hex(),
    "exit": [first.returncode, second.returncode]}))
