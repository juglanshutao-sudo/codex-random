import copy
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

fields = ("all_pair_certificates", "design_breakdown_number", "most_vulnerable_pairs")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/"reopened.json"
    design = "examples/bridge.json"
    options = ["--swap","B2","C","B5","E"]
    verify = ["python","-B","verify_cut.py",design,str(path),*options]
    def check(case, data, want):
        path.write_text(json.dumps(data))
        r=subprocess.run(verify,capture_output=True,text=True)
        assert r.returncode==want,(case,r)
        print(case, "exit",r.returncode,(r.stdout or r.stderr).strip())
    report=json.loads(subprocess.check_output(["python","-B","aftershock.py","cut",design,"--pair","A","D","--all-pairs","--json",*options]))
    single=json.loads(subprocess.check_output(["python","-B","aftershock.py","cut",design,"--pair","A","D","--json",*options]))
    check("genuine selected-only",single,0)
    check("genuine all-pairs",report,0)
    for count in (1,2):
        for keys in itertools.combinations(fields,count):
            subset={k:v for k,v in report.items() if k not in fields or k in keys}
            check("partial "+",".join(keys),subset,1)
    bad=copy.deepcopy(report)
    del bad["all_pair_certificates"]
    bad["design_breakdown_number"]=777
    bad["most_vulnerable_pairs"]=[["not","valid"]]
    check("original forged global claim",bad,1)
    for key,value in (("design_breakdown_number",777),("most_vulnerable_pairs",[["not","valid"]]),("all_pair_certificates",report["all_pair_certificates"][:-1])):
        bad=copy.deepcopy(report);bad[key]=value
        check("all fields present, corrupted "+key,bad,1)
