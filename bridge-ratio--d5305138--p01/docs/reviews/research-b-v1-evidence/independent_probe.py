"""Independent B-role analytic, distribution and persisted-data checks."""
import csv, json, math, platform, sys
from pathlib import Path
import numpy as np, scipy
from bridge_ratio.model import Case, analyze, draw
from bridge_ratio.propagate import simulate, independent_check
from bridge_ratio.moments import check
print(json.dumps({"python":sys.version,"platform":platform.platform(),"numpy":np.__version__,"scipy":scipy.__version__}))
def parse(**errors): return Case.parse(dict(rref=1200.,vin=3.,vout=1.,errors=errors))
c=parse(rref={"halfwidth":2.,"distribution":"triangular"},shared={"halfwidth":.3,"distribution":"triangular"},vin={"halfwidth":.2},vout={"halfwidth":.1,"distribution":"triangular"})
a=analyze(c); expected_cov=np.array([[4/6,0,0],[0,.3**2/6+.2**2/3,.3**2/6],[0,.3**2/6,.3**2/6+.1**2/6]])
np.testing.assert_allclose(a["covariance"],expected_cov,rtol=1e-14,atol=0)
f=lambda x:x[0]*x[2]/(x[1]-x[2]); base=np.array([1200.,3.,1.]); diff=[]
for i,h in enumerate([1e-2,1e-5,1e-5]):
 delta=np.zeros(3);delta[i]=h;diff.append((f(base+delta)-f(base-delta))/(2*h))
np.testing.assert_allclose(a["gradient"],diff,rtol=2e-10)
y,raw=draw(c,np.random.default_rng(67021),400000); empirical=np.cov(raw.T); np.testing.assert_allclose(empirical,expected_cov,rtol=.02,atol=.0004)
print("mixed-law covariance and analytic gradient PASS",json.dumps({"gradient":a["gradient"],"finite_difference":diff,"maximum_covariance_difference":float(np.max(abs(empirical-expected_cov)))}))
# A pure common rectangular voltage offset produces an exactly uniform resistance.
c=Case.parse(dict(rref=1000,vin=2,vout=1,errors={"shared":{"halfwidth":.2}})); s,x=simulate(c,123,[32768,131072],.025); exact=[810.,1190.]
assert s["gap_support_V"]==[1.,1.]
for q,b in zip(exact,s["history"][-1]["bands"]): assert b[0]<=q<=b[1],(q,b)
assert abs(s["gum_u_ohm"]-200/math.sqrt(3))<1e-10
print("exact common-offset uniform law PASS",json.dumps({"exact_quantiles":exact,"reported":s["intervals_ohm"]["mc"],"bands":s["history"][-1]["bands"]}))
# R=1/D, D~Uniform(-0.5,1.5), so invalid mass is .25 and conditional CDF is max(0,1-1/(1.5*r)).
c=Case.parse(dict(rref=1,vin=1.5,vout=1,errors={"vin":{"halfwidth":1}})); s,x=simulate(c,21094,[32768],.00001); ref=independent_check(c,775,400000,s["intervals_ohm"],.01,False); exactmass={}
for name,(lo,hi) in s["intervals_ohm"].items():
 cdf=lambda r:0. if r<=2/3 else 1-1/(1.5*r)
 exactmass[name]=cdf(hi)-cdf(lo); band=ref["methods"][name]["band"]; assert band[0]<=exactmass[name]<=band[1],(name,exactmass[name],band)
assert s["invalid_band"][0]<=.25<=s["invalid_band"][1]; assert s["stopped_by"]=="cap"; assert not s["mean_exists"] and not s["variance_exists"]
print("crossing support exact interval masses / invalid probability / forced cap PASS",json.dumps({"exact_mass":exactmass,"reference":ref,"invalid_band":s["invalid_band"]}))
# Voltage-unit invariance under V -> mV while resistance units stay unchanged.
c1=parse(shared={"halfwidth":.2},vin={"halfwidth":.1},vout={"halfwidth":.05}); c2=Case(c1.rref,1000*c1.vin,1000*c1.vout,tuple(w if i==0 else 1000*w for i,w in enumerate(c1.widths)),c1.laws)
y1,_=draw(c1,np.random.default_rng(558),1000); y2,_=draw(c2,np.random.default_rng(558),1000); np.testing.assert_allclose(y1,y2,rtol=1e-14); np.testing.assert_allclose(analyze(c1)["gum_u_ohm"],analyze(c2)["gum_u_ohm"],rtol=1e-14)
print("voltage-unit invariance PASS")
# Independent closed-form moments: R=1/D for D~Uniform(.5,1.5).
c=Case.parse(dict(rref=1,vin=2,vout=1,errors={"vin":{"halfwidth":.5}})); q=check(c,32); np.testing.assert_allclose([q["mean_ohm"],q["sd_ohm"]],[math.log(3),math.sqrt(4/3-math.log(3)**2)],rtol=1e-12)
print("closed-form independent moments PASS",json.dumps(q))
base=Path("docs/reviews/research-b-v1-evidence/study"); rows=list(csv.DictReader((base/"map.csv").open())); cells=json.loads((base/"cells.json").read_text()); summary=json.loads((base/"summary.json").read_text()); original=json.loads(Path("evidence/study/cells.json").read_text()); assert cells==original
assert len(rows)==len(cells)==24
for row,c in zip(rows,cells):
 n=c["reference"]["valid"]; assert int(row["mc_calls"])==c["history"][-1]["calls"]
 for method,v in c["reference"]["methods"].items(): assert v["mass"]==v["count"]/n; assert float(row[method+"_mass"])==v["mass"]
 trials=[h["calls"] for h in c["history"]]; assert trials==c["settings"]["looks"][:len(trials)]
 if c["stopped_by"]=="cap": assert not c["history"][-1]["converged"]
witness=[int(r["cell"]) for r in rows if r["domain"]=="bounded" and float(r["margin_V"])<=4*float(r["halfwidth_V"]) and (float(r["gum_hi"])<.93 or float(r["gum_lo"])>.97) and float(r["mc_lo"])>=.94 and float(r["mc_hi"])<=.96]
assert witness==summary["h1_witnesses"]
print("persisted CSV/JSON / original-reproduction / independent H1 recomputation PASS",json.dumps({"summary":summary,"mc_calls_total":sum(c["mc_calls"] for c in cells),"reference_calls_total":sum(c["reference"]["calls"] for c in cells),"capped_witnesses":[i for i in witness if cells[i]["stopped_by"]=="cap"]}))
print("ALL INDEPENDENT PROBES PASSED")
