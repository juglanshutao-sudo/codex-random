import csv, itertools, statistics
from pathlib import Path
from experiment import instance
from tandem import Shop, starts, improve

def oracle(data,order,level):
    jobs={j["id"]:j for j in data["jobs"]}
    vals = []
    previous=None
    for key in order:
        job=jobs[key]
        fam=job["family"]
        vals.append(tuple(job[m]+(level*data["setup"][m][previous][fam] if previous else 0) for m in ("m1","m2")))
        previous=fam
    return max(sum(t[0] for t in vals[:i+1])+sum(t[1] for t in vals[i:]) for i in range(len(vals)))

rows=list(csv.DictReader(Path("evidence/v1/paired.csv").open()))
for row in rows:
    level,source=map(int,(row["scale"],row["shop_seed"]))
    d=instance(source)
    ids=sorted(j["id"] for j in d["jobs"])
    scores=[(oracle(d,p,level),p) for p in itertools.permutations(ids)]
    optimum, witness=min(scores)
    assert optimum==int(row["opt"]) and witness==tuple(row["opt_order"].split())
    assert sum(score==optimum for score,_ in scores)==int(row["opt_ties"])
    for arm in ("johnson","family"):
        for stage in ("start","end"):
            assert oracle(d,row[f"{arm}_{stage}"].split(),level)==int(row[f"{arm}_{stage}_makespan"])
print("exact permutation witnesses, tie counts, and four heuristic schedules passed",len(rows))
for seed in [0,1,2,3,4,5,13,47,97]:
    for level in (1,8):
        gaps=[]
        for row in rows:
            if int(row["scale"])!=level: continue
            s=Shop(instance(int(row["shop_seed"])),level)
            a,b=starts(s).values()
            gaps.append(100*(improve(s,a,24,seed)["end_makespan"]-improve(s,b,24,seed)["end_makespan"])/int(row["opt"]))
        print("move seed",seed,"scale",level,"mean delta pp",round(statistics.mean(gaps),6))
