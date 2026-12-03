"""Signal only the outer seats client, then count bytes in a real make -j3 jobserver."""
import json
import os
from pathlib import Path
import select
import shlex
import signal
import subprocess
import sys
import tempfile
import time

def collect(read):
    pool = bytearray()
    while select.select([read], [], [], .025)[0]:
        value = os.read(read, 1)
        if not value: break
        pool.extend(value)
    return bytes(pool)

def driver(project):
    seats = [sys.executable, "-B", str(project / "src/seats.py")]
    flag = next(w for w in shlex.split(os.environ["MAKEFLAGS"]) if w.startswith("--jobserver-auth="))
    auth = flag.split("=", 1)[1]
    if auth.startswith("fifo:"):
        read = os.open(auth[5:], os.O_RDONLY | os.O_NONBLOCK)
        write = os.open(auth[5:], os.O_WRONLY | os.O_NONBLOCK)
        passed = ()
    else:
        read,write=map(int,auth.split(","))
        passed=(read,write)
    before=collect(read)
    assert len(before)==2, before
    os.write(write,before)
    def manifest(name, jobs):
        Path(name).write_text("".join(json.dumps(row)+"\n" for row in jobs))
        return seats+[name]
    code="import pathlib,sys,time; pathlib.Path(sys.argv[1]).touch(); time.sleep(2)"
    inner=manifest("nested",[[sys.executable,"-c",code,f"ready{i}"] for i in range(3)])
    outer=manifest("jobs",[inner])
    client=subprocess.Popen(outer,pass_fds=passed,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        until=time.monotonic()+4
        while not all(Path(f"ready{i}").is_file() for i in range(3)):
            if time.monotonic()>until or client.poll() is not None: raise RuntimeError("real jobserver barrier")
            time.sleep(.005)
        assert not select.select([read],[],[],0)[0]
        client.send_signal(signal.SIGHUP)
        out,err=client.communicate(timeout=5)
        after=collect(read)
        os.write(write,after)
        print(flag,"before",before.hex(),"during=empty","after",after.hex(),"exit",client.returncode)
        print(out,err)
        assert before==after and client.returncode==129
        reports=[json.loads(s) for s in err.splitlines()]
        assert sum(r.get("returncode")==-15 for r in reports)==3
    finally:
        if client.poll() is None:
            client.terminate()
            client.wait(timeout=5)
        os.close(read)
        os.close(write)

if __name__=="__main__":
    project=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:
        driver(project)
    else:
        for mode in ("pipe","fifo"):
            with tempfile.TemporaryDirectory() as directory:
                work=Path(directory)
                command=shlex.join([sys.executable,str(Path(__file__).resolve()),str(project),"recipe"])
                (work/"Makefile").write_text(".PHONY: run\nrun:\n\t+@"+command+"\n")
                env={k:v for k,v in os.environ.items() if k not in ("MAKEFLAGS","MAKELEVEL","MFLAGS","GNUMAKEFLAGS")}
                run=subprocess.run(["make","--no-print-directory","-j3","--jobserver-style="+mode],
                                   cwd=work,env=env,text=True,capture_output=True,timeout=12)
                print("GNU make",mode,"exit",run.returncode, "stdout",run.stdout,"stderr",run.stderr)
                assert run.returncode==0 and not run.stderr
        print("PASS real pipe and FIFO token conservation under SIGHUP")
