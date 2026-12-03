"""Run from a frozen P16 directory. Oracle uses point evaluation along a literal chain."""
import random
import subprocess
import sys
from pathlib import Path

MOD=998244353
def run(inp):
    return subprocess.run([sys.executable,"-B","forest.py"],input=inp,capture_output=True,text=True)
p=run(Path("samples/three.in").read_text())
print("demo",p.returncode,len(p.stdout.splitlines()),p.stdout==Path("samples/three.expected").read_text())
p=run("1\n2 1\npath 1 1 3\ncut 0 1\n")
print("invalid",p.returncode,repr(p.stdout),repr(p.stderr))
n=2048
rng=random.Random(3947991)
func={i:((0 if i==991 else (i*17)%8-4 or 7), i*i%17-3) for i in range(1,n+1)}
lines=[str(n),*(f"{a} {b}" for a,b in func.values())]
want=[]
def append(op, result):
    lines.append(op)
    want.append(result)
for i in range(1,n):
    append(f"link {i} {i+1}","OK")
order=list(range(1,n+1))
def query(left,right,x):
    path=order[min(left,right):max(left,right)+1]
    if right<left:
        path.reverse()
    def value(initial):
        val=initial
        for node in path:
            a,b=func[node]
            val=(a*val+b)%MOD
        return val
    b=value(0)
    a=(value(1)-b)%MOD
    append(f"path {order[left]} {order[right]} {x}",f"AFFINE {a} {b} VALUE {value(x)}")
for stage in range(12):
    pos=rng.randrange(8,n-8)
    a,b=order[pos-1],order[pos]
    append(f"cut {a} {b}","OK")
    append(f"connected {order[0]} {order[-1]}","NO")
    append(f"link {order[-1]} {order[0]}","OK")
    order=order[pos:]+order[:pos]
    append(f"link {order[12]} {order[13]}","CYCLE")
    append(f"cut {order[12]} {order[14]}","NO_EDGE")
    idx=rng.randrange(n)
    func[order[idx]]=(5,stage-7)
    append(f"set {order[idx]} 5 {stage-7}","OK")
    for k in range(20):
        left,right=rng.randrange(n),rng.randrange(n)
        query(left,right,stage-k)
        query(right,left,k-stage)
p=run("\n".join(lines)+"\n")
actual=p.stdout.splitlines()
print("long noncommuting chain",n,"queries",12*40,"total",len(want),"exit",p.returncode,
      "mismatch",sum(x!=y for x,y in zip(actual,want))+abs(len(actual)-len(want)))
digits="9"*5000
r=(pow(10,5000,MOD)-1)%MOD
expected=f"AFFINE {r} {(-r)%MOD} VALUE {(r*r-r)%MOD}"
p=run(f"1\n{digits} -{digits}\npath 1 1 {digits}\n")
print("5000-digit coefficient and query", "exit",p.returncode, "match",p.stdout.strip()==expected,
      "expected",expected,"stderr",p.stderr[:180].strip())
