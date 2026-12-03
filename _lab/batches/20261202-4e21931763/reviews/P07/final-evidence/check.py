"""Run as python check.py <frozen P07> with Node and Python subprocess IPC."""
import itertools, json, math, statistics, subprocess, sys, tempfile
from pathlib import Path
p=Path(sys.argv[1]).resolve()
def cli(*args):
    return subprocess.run(["node",p/"cli.js",*args],capture_output=True,text=True)
def study(first,ref,cut):
    return subprocess.run(["node",p/"study.js",first,"1",str(ref),str(cut),"0.2","0.4"],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp); dest=t/"issued"
    assert cli("open",p/"data/retrofit-demo.json",dest).returncode==0
    note=dest/"technician.txt";note.write_text("leave in place")
    assert (dest/"residuals-2.csv").exists()
    assert cli("import",p/"data/dtu-meta.json",p/"data/dtu-readings.csv",dest).returncode==0
    assert not (dest/"residuals-2.csv").exists() and note.read_text()=="leave in place"
    assert len(json.loads((dest/"workspace.json").read_text())["runs"])==1
    baseline={f.name:f.read_bytes() for f in dest.iterdir() if f.is_file()}
    fail=t/"bad.csv";fail.write_text("pressure_pa,flow\n+55,100\n+65,150\n")
    assert cli("import",p/"data/dtu-meta.json",fail,dest).returncode!=0
    assert baseline=={f.name:f.read_bytes() for f in dest.iterdir() if f.is_file()}
    print("Reviewer replay: two runs -> one with residuals-2 removed; operator note retained; rejected input retains latest complete generation.")
    saved=t/"case.json"
    r=json.loads((dest/"workspace.json").read_text());run=r["runs"][0]
    run.update(direction="positive",pressureMode="corrected",flowUnit="m3/h",readings=[{"pressure":20,"flow":360},{"pressure":30,"flow":540},{"pressure":50,"flow":710},{"pressure":58,"flow":830}])
    saved.write_text(json.dumps(r))
    ans=study(saved,42,25);assert ans.returncode==0
    a=json.loads(ans.stdout)["analysis"]
    data=[v for v in run["readings"] if v["pressure"]>=25]
    assert a["pointIds"]==[2,3,4]
    scenarios=[[r["pressure"] for r in data]]
    for i in range(3):
        for d in [-.1,.1]:
            trial=scenarios[0][:];trial[i]+=d;scenarios.append(trial)
    endpoints=[]
    for ps in scenarios:
        for change in itertools.product([-.2,.2],repeat=3):
            x=list(map(math.log,ps));q=[math.log((r["flow"]+s)/3.6) for r,s in zip(data,change)]
            m=statistics.linear_regression(x,q)
            endpoints.append(math.exp(m.intercept+m.slope*math.log(42)))
    assert all(math.isclose(expect,got,rel_tol=1e-12) for expect,got in zip([min(endpoints),max(endpoints)],a["combinedScenarioResults"]))
    assert study(saved,42,100).returncode!=0 and study(saved,42,25).returncode==0
    print("Custom positive-pressure m3/h run:",len(endpoints),"explicit rounded regressions, covered reference 42 Pa, band",min(endpoints),max(endpoints),"; empty-cut rejection and valid retry.")
