"""Run from the reviewed project directory; optional last argument retains generated paper."""
import json, subprocess, tempfile, sys, zipfile
from functools import lru_cache
from pathlib import Path

def run(*args,stdin=""):
    return subprocess.run([sys.executable,"-B","post.py",*map(str,args)],text=True,input=stdin,capture_output=True)

def next_states(row, orders):
    for i,(mark,weight) in enumerate(row):
        if orders and row[i]==orders[0]:
            yield f"S{i+1}",(row[:i]+row[i+1:],orders[1:])
        if i+1<len(row):
            other,amount=row[i+1]
            if other==mark or amount==weight:
                for side,top in (("L",mark),("R",other)):
                    yield f"{side}{i+1}",(row[:i]+((top,amount+weight),)+row[i+2:],orders)

@lru_cache(None)
def win(row,orders):
    return (not row and not orders) or any(win(*dest) for _,dest in next_states(row,orders))

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp); game=d/"game"; retry=d/"retry"; log=d/"log"
    opened=run("new",game,"--seed",67,"--cards",11)
    print(opened.stdout.strip())
    data=json.loads(game.read_text())["deal"]
    state=tuple(tuple(map(tuple,data[k])) for k in ("cards","orders"))
    code=opened.stdout.split()[1]
    moves=[]
    while True:
        steps=list(next_states(*state))
        good=[(m,s) for m,s in steps if win(*s)]
        bad=[(m,s) for m,s in steps if not win(*s)]
        if moves and bad: break
        m,state=good[-1]; moves.append(m)
    losing=bad[-1][0]
    log.write_text("航次 "+code+"\n"+" ".join(moves+[losing])+"\n")
    p=run("replay",game,"--log",log,"--retry",retry)
    assert p.returncode==0 and f"首次失去胜线：第 {len(moves)+1} 步 {losing}" in p.stdout
    before=retry.read_bytes(); assert json.loads(before)["history"]==moves
    rest=[]
    while state[0]:
        m,state=next((m,s) for m,s in next_states(*state) if win(*s));rest.append(m)
    resumed=run("play",retry,stdin="\n".join(rest+["quit",""]))
    assert "全数送达。" in resumed.stdout
    print("paper first-loss",moves+[losing],"retry history",moves,"resumed win",rest)
    invalid=run("replay",game,*moves,"S99","--retry",retry)
    assert invalid.returncode==2 and retry.read_bytes()==before
    print("illegal row",invalid.stderr.strip())
    z=d/"paper.zip"; assert run("print",game,z).returncode==0
    with zipfile.ZipFile(z) as f:
        assert all(code in f.read(n).decode() for n in ("cards.svg","journal.svg"))
        print("zip pair",f.namelist(),code)
        if len(sys.argv)>1:
            f.extractall(sys.argv[1])
