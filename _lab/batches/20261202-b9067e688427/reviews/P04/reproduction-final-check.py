import itertools,json,math,subprocess,sys
from fractions import Fraction as F
def command(*args, stdin=None):
    return json.loads(subprocess.run([sys.executable,"shelf.py",*args,"--json"],capture_output=True,text=True,input=stdin,check=True).stdout)
n,k,g=14,3,2
tot=math.comb(n,k)
base=F((n-k)*(k*k+k+1-(k-1)*n),k*(k+1)*(k+2))
previous=None
deltas=[]
for j in range(n+1):
    labels=[i+g*(i>j) for i in range(1,n+1)]
    diffs=[]
    for subset in itertools.combinations(labels,k):
        m=max(subset)
        diffs.append((F(k+1,k)*m-1-n)**2-(m-n)**2)
    delta=sum(diffs)/tot
    results=command("layout","--count",str(n),"--draw",str(k),"--gap",str(g),"--after",str(j))["estimators"]
    assert delta==F(results["corrected"]["risk"]["eligible_count"]["mse"])-F(results["maximum"]["risk"]["eligible_count"]["mse"])
    if j:
        step=F(math.comb(j-1,k-1)*g*(2*k*(n+k+1)-(2*k+1)*(2*j+g)),tot*k*k)
        assert delta-previous==step
    previous=delta
    deltas.append(delta)
assert base==deltas[-1]
print("15 gap positions, 364 subsets each; endpoints and peak",deltas[0],deltas[-1],max(deltas),deltas.index(max(deltas)))
top=10**100-1
labels=[top,7,2,top-1,8]
a=command("analyze","-","--law","full",stdin=json.dumps(dict(labels=labels,k=2)))
b=command("analyze","-","--law","compact",stdin=json.dumps(dict(labels=labels,k=2)))
assert all(a[k]==b[k] for k in ("estimators","targets","k","total_subsets"))
support=[m for i,j in b["law"]["support_runs_inclusive"] for m in range(i,j+1)]
assert support==[entry["maximum"] for entry in a["law"]]
assert b["law"]["first_probability"]=="1/10" and b["law"]["last_probability"]=="2/5"
print("100-digit maximum allowed label; compact and full preserve both targets and support")
