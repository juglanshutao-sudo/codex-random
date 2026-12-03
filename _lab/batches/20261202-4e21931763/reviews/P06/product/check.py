"""Audit frozen CLI outputs without importing product modules."""
import csv
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter

project = Path(sys.argv[1]).resolve()
cli = [sys.executable, "-B", str(project / "wardrobe.py")]
def run(*args):
    return subprocess.run(cli+list(args),capture_output=True,text=True)
class Sheet(HTMLParser):
    def __init__(self):
        super().__init__()
        self.articles = 0
        self.sections = 0
    def handle_starttag(self, tag, attrs):
        self.articles += tag == "article"
        self.sections += tag == "section"

def seconds(v):
    minute, second = map(int, v.split(":"))
    return 60*minute+second

def audit(spec, source_calls, path, optimum):
    data = json.loads(path.read_text())
    # Enumerate all simple paths rather than the production all-pairs recurrence.
    places = spec["places"]
    links = {(a,b):t for a,b,t in spec["links"]}
    def walk(a,b):
        if a==b:
            return 0
        others = set(places) - {a,b}
        paths = ([a,*via,b] for n in range(len(others)+1) for via in itertools.permutations(others,n))
        costs = [sum(links[x,y] for x,y in zip(p,p[1:])) for p in paths if all((x,y) in links for x,y in zip(p,p[1:]))]
        return min(costs,default=float("inf"))
    duties={}
    for call in source_calls:
        for i,duty in enumerate(filter(None,call["duties"].split("|")),1):
            duties[f'{call["id"]}#{i}']=(call,duty)
    def slack(left,right):
        a,b=duties[left][0],duties[right][0]
        return seconds(b["start"])-seconds(a["end"])-walk(a["to"],b["from"])
    used=Counter()
    for track in data["tracks"]:
        for i,stop in enumerate(track):
            key=stop["slot"]
            used[key]+=1
            assert stop["duty"]==duties[key][1]
            if i:
                margin=slack(track[i-1]["slot"],key)
                assert margin>=0 and margin==stop["arrival"]["slack"]
    assert used==Counter(duties.keys())
    key=list(duties)
    conflicts=[group for n in range(len(key)+1) for group in itertools.combinations(key,n)
               if all(slack(a,b)<0 and slack(b,a)<0 for a,b in itertools.combinations(group,2))]
    maximum=max(map(len,conflicts))
    assert maximum==len(data["tracks"])==data["minimum"]==optimum
    lower=set(data["lower_bound"])
    assert any(set(g)==lower for g in conflicts if len(g)==maximum)
    print("Duties",len(used),"pairwise-incompatible lower bound",maximum,"feasible tracks",len(data["tracks"]))

with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    venue=project/"demo/venue.json"
    calls=project/"demo/calls.csv"
    with calls.open() as f:
        src=list(csv.DictReader(f))
    original=json.loads(venue.read_text())
    a=t/"initial.json"
    assert run("plan",venue,calls,a,"--crew","3").returncode==0
    audit(original,src,a,3)
    spec=dict(original, revision="reviewer passage closure", links=[v for v in original["links"] if v[:2]!=["Port wing","Starboard wing"]])
    v=t/"updated.json"
    v.write_text(json.dumps(spec))
    old=a.read_bytes()
    err=run("plan",v,calls,a,"--crew","3")
    assert err.returncode==3 and "gap 10s, walk 35s" in err.stderr and a.read_bytes()==old
    b=t/"revised.json"
    assert run("plan",v,calls,b,"--crew","4").returncode==0
    audit(spec,src,b,4)
    assert run("diff",a,b).returncode==0
    print("Closing the directed path changes 3 to 4; rejected old crew budget preserved original file.")
    html=t/"track.html"
    assert run("reopen",a,"--html",html).returncode==0
    document=html.read_bytes()
    assert document==(project/"demo/dresser-sheets.html").read_bytes()
    parser=Sheet()
    parser.feed(document.decode())
    assert (parser.sections,parser.articles)==(3,14)
    pages=subprocess.check_output(["pdftotext","-layout",project/"demo/dresser-sheets.pdf","-"],text=True).split("\f")
    valid=[p for p in pages if p.strip()]
    assert len(valid)==3 and all(f"Dresser {i:02}" in p for i,p in enumerate(valid,1))
    print("Standalone HTML reopened: 3 sections, 14 duties. PDF text extracted from 3 pages.")
    bad=json.loads(old)
    bad["tracks"][0][1]["duty"]="Review corruption"
    a.write_text(json.dumps(bad))
    result=run("reopen",a,"--html",html)
    assert result.returncode==2 and html.read_bytes()==document
    print(result.stderr.strip())
