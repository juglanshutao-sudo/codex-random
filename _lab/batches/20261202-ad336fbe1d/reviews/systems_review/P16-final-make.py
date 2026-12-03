"""Run GNU Make -> runner -> GNU submake -> runner alongside a sibling recipe."""
from collections import Counter
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

seats = [sys.executable, "-B", str(Path(sys.argv[1]).resolve()/"src/seats.py")]
env = {k:v for k,v in os.environ.items() if k not in ("MAKEFLAGS","MAKELEVEL","MFLAGS","GNUMAKEFLAGS","MAKE_TMPDIR")}
worker = """import fcntl,json,sys,time
from pathlib import Path
name=sys.argv[1]
p=Path('tracking')
def log(kind):
    with p.open('a+') as s:
        fcntl.flock(s,fcntl.LOCK_EX)
        s.seek(0)
        rows=[json.loads(line) for line in s]
        count=(rows[-1]['live'] if rows else 0)+(1 if kind=='start' else -1)
        s.write(json.dumps(dict(name=name,kind=kind,live=count))+'\\n')
        s.flush()
        if count==3:
            Path('barrier').touch()
log('start')
limit=time.monotonic()+5
while not Path('barrier').exists():
    if time.monotonic()>=limit: raise RuntimeError('3-way admission stalled')
    time.sleep(.005)
time.sleep(.05)
log('end')
"""

def run_make(work, mode, flag=None):
    args=["make","--no-print-directory",f"--jobserver-style={mode}","-j3","-f","outer.mk"]
    if flag: args.append(flag)
    result=subprocess.run(args,cwd=work,env=env,capture_output=True,text=True,timeout=12)
    print("make",mode,flag or "execute","rc",result.returncode,"stderr",repr(result.stderr))
    return result

with tempfile.TemporaryDirectory() as directory:
    for mode in ("fifo","pipe"):
        work=Path(directory)/mode
        work.mkdir()
        (work/"leaf.py").write_text(worker)
        def tasks(label, commands):
            (work/(label+".jsonl")).write_text("".join(json.dumps(c)+"\n" for c in commands))
        def makefile(name, aggregate, recipes):
            lines=[".PHONY: "+ " ".join([aggregate,*recipes]), aggregate+": "+" ".join(recipes)]
            for label in recipes:
                lines.extend([label+":","\t+@"+shlex.join(seats+[label+".jsonl","--events",label+".events"])+" >"+label+".result"])
            (work/name).write_text("\n".join(lines)+"\n")
        def leaves(group, number):
            return [[sys.executable,"leaf.py",group+"-"+str(i)] for i in range(number)]
        tasks("inner",leaves("inner",5))
        tasks("outer",[["make","--no-print-directory","-f","inner.mk"],*leaves("outer",2)])
        tasks("sibling",leaves("sibling",5))
        makefile("inner.mk","allinner",["inner"])
        makefile("outer.mk","all",["outer","sibling"])
        for flag, rc in [("-n",0),("-q",1),("-t",0)]:
            result=run_make(work,mode,flag)
            assert result.returncode==rc and not (work/"tracking").exists() and not list(work.glob("*.events"))
        result=run_make(work,mode)
        assert result.returncode==0, (result.stdout,result.stderr)
        trace=[json.loads(s) for s in (work/"tracking").read_text().splitlines()]
        starts=Counter(s["name"] for s in trace if s["kind"]=="start")
        ends=Counter(s["name"] for s in trace if s["kind"]=="end")
        peak=max(r["live"] for r in trace)
        assert starts==ends and len(starts)==12 and set(starts.values())=={1} and peak==3 and trace[-1]["live"]==0
        print("PASS",mode,len(starts),"leaves peak",peak,"trace",trace)
