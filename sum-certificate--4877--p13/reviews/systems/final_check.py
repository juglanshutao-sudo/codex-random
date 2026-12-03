"""Retest using public commands and a Fraction-only replay of the linear witness."""
import json
import math
import subprocess
import sys
import tempfile
from fractions import Fraction as Q
from pathlib import Path

project = Path(sys.argv[1]).resolve()

def run(*args, cwd=project):
    return subprocess.run([sys.executable, "-B", *args], cwd=cwd, text=True, capture_output=True)

def solve(r, *flags):
    result = run("ledger.py", "solve", r, *map(str, flags))
    return result.returncode, json.loads(result.stdout)

def verify(script, doc, temp, isolated=False):
    output = Path(temp)/"to-replay.json"
    output.write_text(json.dumps(doc))
    flags = ["-S"] if isolated else []
    return run(*flags, str(project/script), str(output), cwd=temp)

def convolution(a, b):
    coefficients = [Q(0)] * (len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j,y in enumerate(b):
            coefficients[i+j] += x*y
    return coefficients

def shift(v, k):
    return [sum(v[j]*math.comb(j,i)*k**(j-i) for j in range(i,len(v))) for i in range(len(v))]

def dot(y,p):
    return sum(a*b for a,b in zip(y,p))

print("Python",sys.version.split()[0])
with tempfile.TemporaryDirectory() as tmp:
    for r,lo,hi,first,expected in [("n/(n+66)",1,3,"1","2313/2278"),("n/(n+1000)",1,3,"1","502003/501501"),("-2/3",0,4,"1","55/81"),("2",0,2,"-1/2","-7/2")]:
        code,doc=solve(r,"--range",lo,hi,"--first",first)
        assert code==0 and doc["status"]=="certified" and doc["interval"]["endpoint_sum"]==expected
        v=verify("verify.py",doc["proof"],tmp,True)
        assert v.returncode==0
        print(r, first, doc["candidate_degrees"], doc["searched_degree"], doc["interval"]["endpoint_sum"], v.stdout.strip())
    for r in ["n+17","(n+7)/(n+8)","((n+5)^2+1)*(n+8)/((n+6)*((n+6)^2+2))"]:
        code,doc=solve(r)
        assert code==0 and doc["status"]=="no_solution"
        proof=doc["obstruction"]
        v=verify("verify_no_solution.py",proof,tmp)
        assert v.returncode==0
        print(r,v.stdout.strip(),"degrees",proof["candidate_degrees"],"witness",proof.get("left_null_witness"))
        if proof["candidate_degrees"]:
            a,b,c,y = ([Q(x) for x in proof[key]] for key in ("A","B","C","left_null_witness"))
            outcomes = []
            for j in range(max(proof["candidate_degrees"])+1):
                monomial = [Q(0)]*j+[Q(1)]
                outcomes.append(dot(y,convolution(a,shift(monomial,1))) - dot(y,convolution(shift(b,-1),monomial)))
            assert outcomes == [0]*len(outcomes) and dot(y,c)==1
            print("manual y dot all column images",list(map(str,outcomes)),"y dot C",str(dot(y,c)))
            proof["left_null_witness"]=["0"]*len(y)
        else:
            proof["candidate_degrees"]=[0]
        bad=verify("verify_no_solution.py",proof,tmp)
        assert bad.returncode
        print("changed proof rejected",bad.returncode)
    code,doc=solve("(n+1000)/n")
    assert code==2 and doc["status"]=="unsupported" and "obstruction" not in doc
    print("out-of-budget normalization",code,doc["reason"])
