# Independent reproduction review — Where Did the Rain Fall?

Reviewer task `/root/r_repro`. Snapshot `d79daac0bc3ade0994dccf04f8c4c4c1487ba0df` at `/workspace/scratch/review/d79daac0bc3ade0994dccf04f8c4c4c1487ba0df/rain-interval--b50fa832--p07`. Project `P07`. Reviewed December 1, 2026 UTC. The full generator ran from 18:23:08 to 18:23:17 UTC. All experiments used a new directory `/tmp/ember-independent-r-repro-v1/P07` copied from the designated source with pre-existing results and evidence excluded. Runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5 and Matplotlib 3.10.8.

**Verdict.** The experiment, public CLI examples and independent identification-boundary checks pass.

## Reproduction

All seven tests passed. The independent rerun produced 16 storms, 864 grid runs and 21,084 bins with zero model-coverage failures. The separate spike enumerated 834 closure cases with zero analytic mismatches. The rounded and missing tip records again missed truth. Fresh commands from the isolated project directory follow. All these commands exited zero.

```sh
python -B -m unittest -v
python -B experiment.py
python -B rain.py bounds examples/offset.csv --bucket-mm 0.2 --cap-mm-h 36 --bin-s 60 > results/offset-bounds.csv
python -B rain.py witness examples/pair.csv --bucket-mm 0.2 --cap-mm-h 12 --start-s 0 --end-s 60 --mix 0.01 > results/pair-witness.csv
python -B figure.py
python -B spike.py
```

I compared the SHA-256 of every regenerated file below to the same filename in the snapshot's `results/` directory. CSV totals count data rows after the header. The flag MATCH denotes byte equality, including compressed bytes for gzip and image bytes for PNG.

```text
identification.png f66d32b2f35f9763c60131bdd305170f98f50ec3e1992cf2b7d477835333d1d4 MATCH
offset-bounds.csv 21812125097f1c3cb4680663f26c0075a9a1c95ae757606091bb2269b79a2cd2 MATCH rows=7
pair-witness.csv 8d6c4eff24290db5d59800ebee52e268cb604907b06204485d4953c3401dd4be MATCH rows=4
paired.csv 2fc0348e7ef03e787d67ce3e73590abcee1b38c138bc1524b17178462d4e5e68 MATCH rows=4
regimes.csv 8bb651df1fcaf138a3095046024c38d4a6453458740083f6b9eca202b802aa8c MATCH rows=6
runs.csv 7620bf5375dd47973e8bf76c0a804db220150c359131640aa8d36cd578f8e246 MATCH rows=864
storm-truth.csv 9663b7b13b863ec13fb86c80b78eea686fd341e4ca537d889238fc625916b3d3 MATCH rows=1200
stress.csv d3861a46b26dee668573643f97c8f2eb8c0c35a3658ba5d927f7cb88b901d4fd MATCH rows=3
```

## Counterexamples and input handling

**Pass, independent saturated/unsaturated transition.** A 0.2 mm bucket at 12 mm/h tipped at 60, 180 and 240 seconds after reset. The first and third inter-tip periods saturate the cap, while the middle has slack. On the target from 30 to 135 s, the fixed first period contributes 0.1 mm, and the middle contributes between 0.05 and 0.2 mm. The closure is therefore [0.15, 0.30] mm and the uniform value is 0.225 mm. With mix 1/5, the independent integration of the two CLI output traces produced exactly 33/200 and 57/200 mm. A separate threshold-crossing loop found tips at 60, 180 and 240 s for both with zero residual. All segment rates were positive and at most 12 mm/h.

**Pass, exact invalid-input boundary.** The command accepted a 12 mm/h cap. Lowering the cap to 11.999999999 mm/h failed with exit 2, naming the first 60 s interval and its minimum cap, with no output CSV. No unresolved defect from these checks. The coverage result assumes exact observed consecutive tips and a valid cap. The sixteen generated storms provide no field validation.

The following review-only driver ran as `python -B boundary.py` from the isolated project directory. Outputs and hashes above were obtained independently of the author's evidence logs.

```python
import subprocess, sys, csv, io
from pathlib import Path
from fractions import Fraction as F
p=Path('two-saturated.csv'); p.write_text('tip_s\n0\n60\n180\n240\n')
q=[sys.executable,'-B','rain.py']
def run(args):
 return subprocess.run([*q,*args],capture_output=True,text=True)
r=run(['witness',str(p),'--bucket-mm','1/5','--cap-mm-h','12','--start-s','30','--end-s','135','--mix','1/5'])
assert not r.returncode
for trace in ('low','high'):
 rows=[row for row in csv.DictReader(io.StringIO(r.stdout)) if row['trace']==trace]
 total=F(0); volume=F(0); tips=[]
 for row in rows:
  a,b,rate=map(F,(row['start_s'],row['end_s'],row['rate_mm_h']))
  if a>=30 and b<=135: volume += rate*(b-a)/3600
  assert 0<rate<=12
  at_end=total+rate*(b-a)/3600
  if at_end>=F(1,5):
   tips.append(a+(F(1,5)-total)*3600/rate); at_end-=F(1,5)
  total=at_end
 print(trace,'target',volume,'tips',*(str(t) for t in tips),'residual',total)
 assert volume=={'low':F(33,200),'high':F(57,200)}[trace] and tips==[60,180,240] and not total
for cap in ('12','11999999999/1000000000'):
 r=run(['bounds',str(p),'--bucket-mm','1/5','--cap-mm-h',cap,'--bin-s','60']); print('cap',cap,'rc',r.returncode,'stdout bytes',len(r.stdout),'stderr',r.stderr.strip())
```

```text
low target 33/200 tips 60 180 240 residual 0
high target 57/200 tips 60 180 240 residual 0
cap 12 rc 0 stdout bytes 232 stderr 
cap 11999999999/1000000000 rc 2 stdout bytes 0 stderr rain: interval (0, 60] requires at least 12 mm/h
```
