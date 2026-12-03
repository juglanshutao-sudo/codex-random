"""Three direct cooperating clients. All four leaves ignore TERM and have bounded lifetimes."""
from collections import Counter
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import time

seats=[sys.executable,"-B",str(Path(sys.argv[1]).resolve()/"src/seats.py")]
with tempfile.TemporaryDirectory() as directory:
    work=Path(directory)
    def manifest(label, items):
        path=work/(label+".tasks")
        path.write_text("".join(json.dumps(a)+"\n" for a in items))
        return seats+["--events",str(work/(label+".events")),str(path)]
    code=("from pathlib import Path; import signal,sys,time; "
          "signal.signal(signal.SIGTERM,signal.SIG_IGN); Path(sys.argv[1]).touch(); time.sleep(3)")
    leaves=[[sys.executable,"-c",code,str(work/str(i))] for i in range(4)]
    inner=manifest("inner",leaves)
    middle=manifest("middle",[inner])
    outer=manifest("outer",[["/bin/sh","-c",'exec "$@"',"exec-wrapper",*middle]])
    read,write=os.pipe()
    initial=bytes.fromhex("005aff")
    os.write(write,initial)
    clean={k:v for k,v in os.environ.items() if k not in ("MAKEFLAGS","MAKELEVEL","MFLAGS","GNUMAKEFLAGS")}
    runner=None
    try:
        runner=subprocess.Popen(outer,env=dict(clean,MAKEFLAGS=f"--jobserver-auth={read},{write}"),
                                pass_fds=(read,write),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        deadline=time.monotonic()+6
        while not all((work/str(i)).exists() for i in range(4)):
            if time.monotonic()>deadline or runner.poll() is not None: raise RuntimeError("arrival barrier")
            time.sleep(.005)
        assert not select.select([read],[],[],0)[0]
        start=time.monotonic()
        runner.send_signal(signal.SIGTERM)
        stdout,stderr=runner.communicate(timeout=6)
        elapsed=time.monotonic()-start
        remaining=os.read(read,64) if select.select([read],[],[],.05)[0] else b""
        print("outer",runner.returncode,"elapsed",round(elapsed,4),"pool before",initial.hex(),"after",remaining.hex())
        print(stdout,stderr)
        for layer in ("inner","middle","outer"):
            events=[json.loads(l) for l in (work/(layer+".events")).read_text().splitlines()]
            print(layer, "status",[(e["line"],e["event"],e["slot"],e.get("hex")) for e in events])
            assert sum(e["event"]=="release" for e in events)==(4 if layer=="inner" else 1)
        nested=[json.loads(l) for l in stderr.splitlines()]
        assert sorted(r["returncode"] for r in nested if r.get("type")=="task")==[-9,-9,-9,-9,143]
        assert runner.returncode==143 and Counter(initial)==Counter(remaining)
        print("PASS nested cancellation and token multiset")
    finally:
        if runner is not None and runner.poll() is None:
            runner.terminate()
            runner.wait(timeout=5)
        os.close(read)
        os.close(write)
