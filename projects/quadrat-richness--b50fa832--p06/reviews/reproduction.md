# Independent reproduction review — Quadrat Richness Under Clustering

Reviewer task `/root/r_repro`. Snapshot `05b2726510848b4971d327564f954dd9af59eb0a` at `/workspace/scratch/review/05b2726510848b4971d327564f954dd9af59eb0a/quadrat-richness--b50fa832--p06`. Project `P06`. Reviewed December 1, 2026 UTC. The full generator ran from 18:23:08 to 18:23:24 UTC. All experiments used a new directory `/tmp/ember-independent-r-repro-v1/P06` copied from the designated source with pre-existing results and evidence excluded. Runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8.

**Verdict.** The prespecified complete-data study reproduces. The analysis accepts an incomplete survey matrix.

## Reproduction

All 11 tests passed. I independently regenerated 16,128 survey records from the default seed, 1,344 map contrasts and 126 oracle comparisons. The clean primary contrast is 18.859848022460938 species (bootstrap endpoints 18.420729064941405 and 19.281531524658202). Fresh commands from the isolated project directory follow. All these commands exited zero.

```sh
python -B -m unittest -v
python -B experiment.py --output results/surveys.csv.gz
python -B analyze.py --raw results/surveys.csv.gz --out results
python -B oracle.py --raw results/surveys.csv.gz --output results/oracle.csv
python -B figure.py --evidence results
python -B spike.py
```

I compared the SHA-256 of every regenerated file below to the same filename in the snapshot's `evidence/` directory. CSV totals count data rows after the header. The flag MATCH denotes byte equality, including compressed bytes for gzip and image bytes for PNG.

```text
contrasts.csv d1de2bb51ff7a2ae01a2351e2971157f8d6af56cae108944034e9f1fb0dcc354 MATCH rows=42
contrasts.png 3ecf5d919173127b16eb2ea358ec6c5f0575dfeb85ea10c98cebed832c903921 MATCH
map_contrasts.csv df5ee3b619c639a4fd5374e30edc64ba068aefed57eff699f25a2c4f7f767780 MATCH rows=1344
oracle.csv 56b80ddfd255fd88f0f6ad8c58984fb79dc122ff0e2a9b5491db8de2b0fb1bab MATCH rows=126
primary.csv 9ad9ab9280b8639bab9829768a3244271c1562fe502897d7a1816ca285819de1 MATCH rows=1
summaries.csv 84b1ee163094b2f29a14c2733fac1f809d926f527b9efd459e1a77f99ecdb8db MATCH rows=378
surveys.csv.gz 2fb47cc6fbd83b78d0c87059a57b5502d6ad90c13208c67bf78450cda735b372 MATCH rows=16128
surveys.png 4923e491f706027894dfd3f52e21dd738d8244e2bc6d6acd6ee6a3a7392c6794 MATCH
```

## Counterexamples and input handling

**Pass, independent complete-census boundary.** I wrote a reverse-ordered 4×4 checkerboard CSV with two mutually exclusive species and a third, absent species. All three survey designs with 16 plots reported observed and true richness two, zero Q1 and Q2, both corrected estimates two, and complete incidence coverage. All returned 16 distinct coordinates. Requesting six square strata returned status 2 and zero bytes on standard output.

**Open, medium severity for reanalysis.** I removed the eight nearest and stratified replicate rows for one primary map (toroidal radius 3, heavy margin, 16 plots, map 0). Its four uniform replicates remained. The incomplete analysis exited zero, emitted 1,343 map contrasts and silently changed the pooled estimate to 18.84928697155368 (endpoints 18.42319518058531 and 19.241775955692415). The pair checker only sees maps represented in a paired design and cannot detect this loss. Validate shared map and replicate identities across all three designs, before writing summaries, and permit nondefault run sizes through an explicit or observed consistent design. Absolute impact depends on which map is missing. The 16,128-row archived file passed the independent byte comparison.

The following review-only driver ran as `python -B boundary.py` from the isolated project directory. Outputs and hashes above were obtained independently of the author's evidence logs.

```python
import csv, gzip, json, subprocess, sys
from pathlib import Path
from itertools import product
q=[sys.executable,'-B','quadrat.py']
p=Path('checker.csv')
with p.open('w') as f:
 w=csv.writer(f); w.writerow(['x','y','black','white','absent'])
 for x,y in reversed(list(product(range(4), repeat=2))):
  b=(x+y)%2; w.writerow([x,y,b,1-b,0])
for design in ['nearest','uniform','stratified']:
 r=subprocess.run([*q,'--map',str(p),'--plots','16','--design',design],capture_output=True,check=True)
 v=json.loads(r.stdout); sig=tuple(v[k] for k in ('truth','observed','q1','q2','chao2','jack1','incidence_coverage'))
 print('all plots',design,sig)
 assert sig==(2,2,0,0,2,2,1) and len(set(tuple(c) for c in v['cells']))==16
r=subprocess.run([*q,'--map',str(p),'--plots','6','--design','stratified'],capture_output=True)
print('CLI',r.returncode,r.stderr.decode().splitlines()[-1],len(r.stdout))
with gzip.open('results/surveys.csv.gz','rt') as src,gzip.open('missing-map.csv.gz','wt') as dst:
 reader=csv.DictReader(src); w=csv.DictWriter(dst,fieldnames=reader.fieldnames); w.writeheader(); removed=0
 for r in reader:
  if (r['boundary'],r['pattern'],r['margin'],r['plots'],r['map_id'])==('torus','patch3','heavy','16','0') and r['design'] in ('nearest','stratified'):
   removed+=1
  else:w.writerow(r)
r=subprocess.run([sys.executable,'-B','analyze.py','--raw','missing-map.csv.gz','--out','incomplete'],capture_output=True)
print('omitted paired rows',removed,'exit',r.returncode,'stdout',r.stdout.decode().splitlines()[0])
print('archive vs dropped mean and limits')
for f in ['results/primary.csv','incomplete/primary.csv']:
 print(Path(f).read_text().splitlines()[1])
```

```text
all plots nearest (2, 2, 0, 0, 2.0, 2.0, 1.0)
all plots uniform (2, 2, 0, 0, 2.0, 2.0, 1.0)
all plots stratified (2, 2, 0, 0, 2.0, 2.0, 1.0)
CLI 2 quadrat.py: error: stratified plots must form equal square strata dividing the side 0
omitted paired rows 8 exit 0 stdout 378 design-by-estimator summaries, 1343 map contrasts
archive vs dropped mean and limits
20.310546875,1.4506988525390625,18.859848022460938,18.420729064941405,19.281531524658202
20.30796370967742,1.45867673812374,18.84928697155368,18.42319518058531,19.241775955692415
```
