# Specimen Radius · independent final verification

Reviewer `/root/review_practical`, UTC 2026-12-02. The coordinator identified the source as `d1a329d`. File SHA-256 values below identify the reviewed implementation and reference outputs. The reviewer wrote temporary inputs and outputs outside the project and ran CPython 3.12.14.

**Decision.** Approve screening and sequential curator handoff. Twelve tests passed. The synthetic queue reproduced 10/8/5 records, reviews and institution matches. The four NHMUK records produced four unknown-uncertainty reviews and zero matches. Preparing a fresh sheet yielded eight rows. Reconciling the completed sample yielded two resolved and six unresolved; all three example result directories matched byte for byte. The concurrency tests cover attempts to publish into the same directory and edits during an apply. Independent curator copies submitted to different destinations create separate branches; the documented handoff continues from the prior cumulative sheet. The four public fossils provide import coverage, with no estimate of field accuracy.

## Documented entry points

Run from `specimen-radius--003c--p06` in a fresh shell. All output comparisons succeeded. The test runner reported `Ran 12 tests in 0.209s` and `OK`.

```sh
set -e
t=$(mktemp -d)
export CHECK_DIR="$t"
python3 -B -m unittest discover -s tests -v
python3 -B screen.py examples/occurrence.txt examples/institutions.csv "$t/review" --radius-m 100
python3 -B screen.py examples/nhm-fossils/occurrence.tsv examples/institutions.csv "$t/nhm" --radius-m 100
python3 -B review.py prepare "$t/review" "$t/sheet"
python3 -B review.py apply "$t/review" examples/curator-sheet "$t/result"
diff -qr examples/curator-result "$t/result"
diff -qr examples/worked "$t/review"
diff -qr examples/nhm-fossils/screen "$t/nhm"
```

## Independent adversarial reproduction

Use the same shell and working directory as above. This invokes separate processes through the public commands and reopens their results.

```sh
python3 -B - <<'PY'
import concurrent.futures, csv, json, os, shutil, subprocess, sys, time
from pathlib import Path
t=Path(os.environ['CHECK_DIR'])
def run(script,*args):
    return subprocess.run([sys.executable,'-B',script,*map(str,args)],capture_output=True,text=True)
def rows(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))
def write(p, data):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
run_path=t/'review'; source=t/'sheet'; dest=t/'same-dest'
with concurrent.futures.ThreadPoolExecutor(2) as e:
    runs=list(e.map(lambda _:run('review.py','apply',run_path,source,dest),range(2)))
assert sorted(r.returncode for r in runs)==[0,2]
assert len(rows(dest/'unresolved.csv'))==8 and not rows(dest/'resolved.csv')
p=run('screen.py','examples/occurrence.txt','examples/institutions.csv',t/'other','--radius-m','0')
assert p.returncode==0
stale=run('review.py','apply',t/'other',source,t/'wrong')
assert stale.returncode==2 and not (t/'wrong').exists()
n=t/'bad.tsv'
n.write_text('occurrenceID\tdecimalLatitude\tdecimalLongitude\tcoordinateUncertaintyInMeters\nA\t5_1.496111111\t-0.176111111\t1\nB\t51.496111111\t-0.176111111\t1_0\n')
assert run('screen.py',n,'examples/institutions.csv',t/'bad').returncode==0
assert [r['reason'] for r in rows(t/'bad/records.csv')]==['invalid_coordinates','invalid_uncertainty'] and not rows(t/'bad/matches.csv')
# Build a longer run so a real subprocess edit overlaps writing the next release.
n=t/'long.csv'; n.write_text('occurrenceID,decimalLatitude,decimalLongitude\n'+''.join(f'R{i},51,-1\n' for i in range(12000)))
assert run('screen.py',n,'examples/institutions.csv',t/'long').returncode==0
assert run('review.py','prepare',t/'long',t/'editable').returncode==0
p=subprocess.Popen([sys.executable,'-B','review.py','apply',t/'long',t/'editable',t/'race'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
deadline=time.monotonic()+10
while not list(t.glob('.specimen-radius-*/resolved.csv')):
    if p.poll() is not None or time.monotonic()>deadline: raise RuntimeError('missed edit window')
    time.sleep(.001)
with (t/'editable/decisions.csv').open('a') as f: f.write('\n')
out,err=p.communicate(timeout=10)
assert p.returncode==2 and not (t/'race').exists() and 'changed during reconciliation' in err
print('two publishers targeting one output:',sorted(r.returncode for r in runs),'; reopened 8 unresolved')
print('stale sheet:',stale.stderr.strip(),'; malformed rows:',[r['reason'] for r in rows(t/'bad/records.csv')])
print('12,000-row concurrent edit:',p.returncode,err.strip(),'; published?',(t/'race').exists())
PY
```

Observed output, with all assertions passing.

```text
two publishers targeting one output: [0, 2] ; reopened 8 unresolved
stale sheet: review: stale sheet: screening inputs, parameters or results differ ; malformed rows: ['invalid_coordinates', 'invalid_uncertainty']
12,000-row concurrent edit: 2 review: source reports or decision sheet changed during reconciliation ; published? False
```

## SHA-256 fingerprints

```text
b1fd4a595b294e36605d9375db1cdf3bf320c47452d5d69fee293618201261e7  review.py
401c590433ea693b45e66eb9796e7acf6ba7996064bac6994c939d3ec17983f6  screen.py
8b539bd3c2a332d78517516b50578262bf1a423adde3e66cb04d2f2e88580858  spatial.py
8a57ea89bd3a59f37378dc20f71420da8b2fe17243f768e864263a193811fce3  README.md
37f127aa1811e5e28d1173899943b957a43a134aed264a82b6ccc665af884df9  examples/nhm-fossils/occurrence.tsv
6fe5f67f7092c47cb3b375ce9dd3720e8720d104ba14e649d08f4b599bee8366  examples/nhm-fossils/screen/summary.json
8d22c545f90d7a60e262c9561495f2d43dfa1da6a59edd8b8919733e524de3c8  examples/curator-result/reconciliation.json
```
