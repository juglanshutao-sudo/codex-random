"""From the frozen project root: independently render manuscript and re-open both reports."""
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def person(family, given, **fields):
    return dict(family=family, given=given, **fields)

def cli(*args, std=None):
    result = subprocess.run(args, input=std, text=True, capture_output=True, check=True)
    return result.stdout

with TemporaryDirectory() as temp:
    dest = Path(temp)
    lib, selected, report = (dest/f for f in ("records.json","selected.json","report.json"))
    lee, jim, john = person("Lee","Hong"), person("Roy","Jim"), person("Roy","John")
    jan = person("Meer","Jan", **{"dropping-particle":"van"})
    judy, park = person("Meer","Judy"), person("Park","Mina")
    cited = [[lee,jim,jan], [lee,john,jan], [lee,jim,judy,park]]
    records = [dict(id=k,title=k,type="book",author=people,issued={"date-parts":[[2020]]})
               for k,people in zip(("a","b","c"),cited)]
    for case, pick, source in [
        ("three",list("abc"), records), ("without-middle",list("ac"),records),
        ("same-three-reversed",list("cba"),list(reversed(records))),
        ("revised-third-family",list("abc"), copy.deepcopy(records))]:
        if case == "revised-third-family":
            source[2]["author"][2]["family"] = "Lane"
        selected.write_text(json.dumps(pick))
        lib.write_text(json.dumps(source))
        for style in ("editor","suffix"):
            cli(sys.executable,"-B","lens.py","analyze",lib,selected,"--style",style,"--format","json","-o",report)
            out=json.loads(report.read_text())
            labels=[r["final"] for r in out["rows"]]
            assert all(x in cli(sys.executable,"-B","lens.py","show", report) for x in labels)
            md="---\nsuppress-bibliography: true\n---\n\n" + "\n\n".join(f"[@{k}]" for k in pick)
            oracle=cli("pandoc","--citeproc","--csl",f"styles/{style}.csl","--bibliography",lib,
                       "-f","markdown","-t","plain","--wrap=none",std=md).strip().split("\n\n")
            print(case,style,"MATCH" if labels==oracle else "MISMATCH")
            for k,a,b in zip(pick,labels,oracle):
                print(k,"CLI =",a,"| PANDOC =",b)
            if style=="editor":
                print("steps",[r["operation"] for r in out["rounds"]])
        if case.startswith("revised"):
            prior=dest/"prior.json"; prior.write_text(json.dumps(records))
            cli(sys.executable,"-B","lens.py","compare",prior,lib,selected,"--format","json","-o",report)
            diff=json.loads(report.read_text())["changes"]
            print("comparison",[(r["id"],r["edited"],r["before"],r["after"]) for r in diff])
