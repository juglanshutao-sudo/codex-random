"""Compare normal CLI output against raw CSL and raw input passed directly to Pandoc."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def cmd(*args, **kwargs):
    return subprocess.run(args, capture_output=True, text=True, **kwargs)

with TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    sel = tmp/"selection.json"
    sel.write_text('["a","b"]')
    stem = {"family":"Meer","given":"Jane"}
    prefix = {"family":"Wu","given":"Li"}
    final = {"family":"Singh","given":"Raj"}
    for name, field in (("retained","non-dropping-particle"),("omitted","dropping-particle")):
        groups = [[prefix,stem,final],[prefix,{"family":"Meer","given":"Jan",field:"van"},final]]
        lib = tmp/"lib.json"
        lib.write_text(json.dumps([dict(id=i,type="book",title=i,author=g,issued={"date-parts":[[2020]]})
                                   for i,g in zip(("a","b"),groups)]))
        for style in ("editor","suffix"):
            out = tmp/"report.json"
            cmd(sys.executable,"-B","lens.py","analyze",lib,sel,"--style",style,"--format","json","-o",out).check_returncode()
            report=json.loads(out.read_text())
            actual=[r["final"] for r in report["rows"]]
            reopened=cmd(sys.executable,"-B","lens.py","show",out)
            assert all(x in reopened.stdout for x in actual)
            independent=cmd("pandoc","--citeproc","--bibliography",lib,"--csl",f"styles/{style}.csl",
                            "-f","markdown","-t","plain","--wrap=none",
                            input="---\nsuppress-bibliography: true\n---\n\n[@a]\n\n[@b]")
            independent.check_returncode()
            oracle=independent.stdout.strip().split("\n\n")
            print(name,style,"MATCH" if actual==oracle else "MISMATCH","CLI",actual,"PANDOC",oracle)
            print("rounds",[(r["operation"],r["fields"]) for r in report["rounds"]])
