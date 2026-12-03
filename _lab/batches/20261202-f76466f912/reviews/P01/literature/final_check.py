import itertools,json,pathlib,subprocess,tempfile
def cmd(*args): return json.loads(subprocess.check_output(["python","-B","aftershock.py",*args]))
d=json.load(open("examples/bridge.json")); blocks=d["blocks"]
g=cmd("frontier","examples/bridge.json","--pair","A","D","--json")
seen=set()
for out in g["outcomes"]:
    expected=sorted(sorted(b) for b in out["blocks"].values())
    assert out["action_count"]==len(out["swaps"])
    for a,i,b,j in out["swaps"]:
        assert (a,i,b,j) not in seen
        seen.add((a,i,b,j))
        update={k:list(v) for k,v in blocks.items()}
        update[a][update[a].index(i)]=j
        update[b][update[b].index(j)]=i
        assert sorted(sorted(v) for v in update.values())==expected
print("witness actions",len(seen),"robust",g["robust_actions"],"groups",[(r["intact_selected"],r["design_count"],r["action_count"]) for r in g["robust_groups"]])
with tempfile.TemporaryDirectory() as td:
    for opts in [[],["--swap","B2","C","B5","E"]]:
        x=cmd("cut","examples/bridge.json","--pair","A","D","--all-pairs","--json",*opts)
        p=pathlib.Path(td)/"cert.json"; p.write_text(json.dumps(x))
        chk=["python","-B","verify_cut.py","examples/bridge.json",str(p),*opts]
        assert subprocess.run(chk,capture_output=True).returncode==0
        print("cut and full-design breakdown",x["cut_certificate"]["minimum_lost_blocks"],x["design_breakdown_number"],"all",len(x["all_pair_certificates"]))
        x["cut_certificate"]["cut_blocks"]=[]
        p.write_text(json.dumps(x))
        q=subprocess.run(chk,capture_output=True,text=True)
        assert q.returncode!=0
        print("corruption",q.returncode,q.stderr.strip())
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)/"mixed-mode.json"
    x=json.load(open("evidence/cut-exchange.json"))
    del x["all_pair_certificates"]
    x["design_breakdown_number"]=777
    x["most_vulnerable_pairs"]=[["not","valid"]]
    p.write_text(json.dumps(x))
    q=subprocess.run(["python","-B","verify_cut.py","examples/bridge.json",str(p),"--swap","B2","C","B5","E"],capture_output=True,text=True)
    print("incomplete collective report with forged breakdown 777",q.returncode,q.stdout.strip() or q.stderr.strip())
