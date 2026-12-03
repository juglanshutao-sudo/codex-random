"""Test token conservation across two cooperating jobserver clients and one outer signal."""
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import time

seats = [sys.executable, "-B", str(Path(sys.argv[1]).resolve() / "src/seats.py")]
environment = {k:v for k,v in os.environ.items() if k not in ("MAKEFLAGS","MAKELEVEL","MFLAGS","GNUMAKEFLAGS")}

def store(path, commands):
    path.write_text("".join(json.dumps(c)+"\n" for c in commands))

def leaf(work, i):
    return [sys.executable, "-c", "from pathlib import Path; import sys,time; "
            "Path(sys.argv[1]).touch(); time.sleep(.8)", str(work / f"ready{i}")]

def check(work, cancel):
    work.mkdir()
    outer, inner = work/"outer.jsonl", work/"inner.jsonl"
    store(inner,[leaf(work,1),leaf(work,2)])
    store(outer,[seats+["--events",str(work/"inner.events"),str(inner)]])
    read, write = os.pipe()
    try:
        os.write(write,b"Q")
        command = seats+["--events", str(work/"outer.events"),str(outer)]
        env = dict(environment,MAKEFLAGS=f"--jobserver-auth={read},{write}")
        runner = subprocess.Popen(command, pass_fds=(read,write),env=env,
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline = time.monotonic()+4
            while not all((work/f"ready{i}").exists() for i in [1,2]):
                if time.monotonic() >= deadline or runner.poll() is not None:
                    raise RuntimeError("nested leaf barrier failed")
                time.sleep(.005)
            assert not select.select([read],[],[],0)[0]
            if cancel:
                runner.send_signal(signal.SIGTERM)
            out, err = runner.communicate(timeout=4)
        finally:
            if runner.poll() is None:
                runner.terminate()
                runner.wait(timeout=4)
        after = os.read(read,32) if select.select([read],[],[],.15)[0] else b""
        print("mode", "TERM" if cancel else "complete", "outer_rc",runner.returncode,
              "before=51 at_barrier=empty after="+after.hex(), "outer_stdout",out.strip(),"inner_stdout/stderr",err.strip())
        for who in ("outer","inner"):
            print(who,"events",(work/(who+".events")).read_text().strip())
        return (runner.returncode, after.hex())
    finally:
        os.close(read)
        os.close(write)

with tempfile.TemporaryDirectory() as d:
    base=Path(d)
    result = [check(base/str(i), i!=0) for i in range(4)]
    print("RESULTS",result,"expected",[(0,"51")]+[(143,"51")]*3)
    if "--require-pass" in sys.argv[2:]:
        assert result == [(0,"51")] + [(143,"51")]*3
