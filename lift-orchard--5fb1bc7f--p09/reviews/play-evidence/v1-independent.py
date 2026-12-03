"""Run with cwd set to an extracted V1 project. Writes fixtures under /tmp."""
import csv
import json
from pathlib import Path
import random
import subprocess
import tempfile

def run(*args, expected=0, quiet=False):
    result = subprocess.run(args, text=True, capture_output=True)
    assert result.returncode == expected, (args, result)
    if not quiet:
        print("$", *args, "rc", result.returncode, (result.stdout + result.stderr).strip())
    return result.stdout

with tempfile.TemporaryDirectory(prefix="orchard-review-") as temp:
    d = Path(temp)
    inp, cert, full, output, bad = [d/name for name in ("case.json","cert.json","full.json","roots.csv","altered.json")]
    problem = {"coefficients":[0,-9,0,1],"prime":3,"exponent":4}
    inp.write_text(json.dumps(problem))
    run("./run","solve",inp,"--budget","3","-o",cert)
    run("./run","inspect",cert)
    output.write_text("SENTINEL")
    run("./run","export",cert,"-o",output,expected=2)
    assert output.read_text()=="SENTINEL"
    for budget in (1,2,4,999):
        run("./run","resume",cert,"--budget",str(budget),"-o",cert)
    run("./run","solve",inp,"-o",full)
    assert cert.read_bytes()==full.read_bytes()
    run("python3","-B","checker.py",cert,"--problem",inp)
    run("./run","export",cert,"-o",output)
    rows = list(csv.DictReader(output.open()))
    roots = sorted(int(row["residue"]) for row in rows)
    assert roots == [x for x in range(81) if (x**3-9*x)%81==0]
    print("independent complete roots", roots)
    obj=json.loads(cert.read_text())
    obj["families"][0][2]-=1
    bad.write_text(json.dumps(obj))
    run("python3","-B","checker.py",bad,"--problem",inp,expected=2)
    invalid={**problem,"prime":9}
    bad.write_text(json.dumps(invalid))
    run("./run","solve",bad,"-o",cert,expected=2)
    assert cert.read_bytes()==full.read_bytes()
    rng=random.Random(58891)
    for k in range(35):
        p=rng.choice([2,3,5,7,11]); e=rng.choice([1,2,3])
        coefficients=[rng.randint(-15,15) for j in range(1+rng.randrange(7))]
        if k%7==0:coefficients=[0]
        inp.write_text(json.dumps(dict(coefficients=coefficients,prime=p,exponent=e)))
        run("./run","solve",inp,"-o",cert,quiet=True)
        run("python3","-B","checker.py",cert,"--problem",inp,quiet=True)
        run("./run","export",cert,"-o",output,quiet=True)
        vals=sorted(int(row['residue']) for row in csv.DictReader(output.open()))
        assert vals==[x for x in range(p**e) if sum(a*x**j for j,a in enumerate(coefficients))%p**e==0]
    print("35 additional independent direct-power oracle inputs passed, seed 58891")
    for coeff in ([-1,1],[0]):
        inp.write_text(json.dumps(dict(coefficients=coeff,prime=251,exponent=128)))
        run("./run","solve",inp,"--budget","380","-o",cert)
        run("python3","-B","checker.py",cert,"--problem",inp)
        r=json.loads(cert.read_text())
        print("extreme:", coeff, r["status"], "events",len(r["branches"]), "pending parents",sum(g[-1] for g in r["frontier"]), "bytes",cert.stat().st_size)
        if coeff==[-1,1]:assert r["status"]=="complete" and r["families"][0][0]==1
        else:assert r["status"]=="partial"
