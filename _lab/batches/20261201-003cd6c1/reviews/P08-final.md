# Gesture Folio · independent final verification

Reviewer `/root/review_practical`, UTC 2026-12-02. The coordinator identified the source as `f91488e`. File SHA-256 values below identify the reviewed implementation and reference outputs. The reviewer wrote temporary inputs and outputs outside the project and ran CPython 3.12.14.

**Decision.** Approve the archive, correction and evaluation workflows. Nine tests passed. The original demo, 1,920-trace evaluation, corrected CLI casebook and transfer report all matched deposited JSON byte for byte. The independent classifier below used two models loaded from the CLI-trained casebook. It determined the three newly accepted unknown strokes were classified as arrow. The 23 net additional correct arrows coexist with three new false accepts. This result describes one correction and three held-out writers. Adjacent duplicates already discarded by historical imports cannot be reconstructed.

## Documented entry points

Run from `gesture-folio--003c--p08` in a fresh shell. All output comparisons succeeded. The test runner reported `Ran 9 tests in 2.136s` and `OK`.

```sh
set -e
t=$(mktemp -d)
export CHECK_DIR="$t"
zip=/workspace/prep003/gesture-xml.zip
python3 -B -m unittest -v
python3 -B demo.py "$t/demo" > "$t/demo.json"
python3 -B evaluate.py "$zip" > "$t/results.json"
python3 -B replay.py "$zip" "$t/casebook" > "$t/session.json"
python3 -B transfer.py "$zip" > "$t/transfer.json"
cmp "$t/demo.json" evidence/demo.json
cmp "$t/results.json" evidence/uw-results.json
cmp "$t/session.json" evidence/uw-session.json
cmp "$t/transfer.json" evidence/uw-transfer.json
```

## Independent adversarial reproduction

Use the same shell and working directory as above. This invokes separate processes through the public commands and reopens their results.

```sh
python3 -B - <<'PY'
import bisect,csv,hashlib,json,math,os,re,sqlite3,subprocess,sys,zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree
t=Path(os.environ['CHECK_DIR'])
def cli(*args,data=None):
    return subprocess.run([sys.executable,'-B','folio.py',*map(str,args)],input=data,capture_output=True,text=True)
def row(points): return json.dumps([{'id':'line-A','label':'line','points':points}])
db=t/'raw.db'
raw=[[0,0],[0,0],[1,1],[1,1],[1,2]]
assert cli('import',db,'-',data=row(raw)).returncode==0
assert json.loads(cli('import',db,'-',data=row(raw)).stdout)['unchanged']==1
assert cli('import',db,'-',data=row([raw[0],raw[2],raw[4]])).returncode==2
with sqlite3.connect(db) as c: assert json.loads(c.execute('SELECT points FROM samples').fetchone()[0])==raw
for key in ['-1','0',str(2**63)]:
    for mode,options in [('inspect',[]),('resolve',['--unknown'])]:
        p=cli(mode,db,key,*options)
        assert p.returncode==2 and 'positive signed 64-bit integer' in p.stderr
# Read both saved models from separate CLI training runs. Independently implement
# arc-length sampling, RMS, radius and runner-up comparison for the holdout.
def normalize(raw):
    p=[(x,y) for x,y in raw]
    s=max(max(z)-min(z) for z in zip(*p))
    ar=[0]
    for a,b in zip(p,p[1:]): ar.append(ar[-1]+math.dist(a,b))
    v=[]
    for i in range(32):
        loc=i*ar[-1]/31
        j=min(len(p)-1,max(1,bisect.bisect_left(ar,loc)))
        k=(loc-ar[j-1])/(ar[j]-ar[j-1]) if ar[j]!=ar[j-1] else 0
        v.append(tuple((a+k*(b-a))/s for a,b in zip(p[j-1],p[j])))
    means=[sum(z)/32 for z in zip(*v)]
    return [(x-means[0],y-means[1]) for x,y in v]
def classify(path,model):
    score=[]
    for label,c in model['classes'].items():
        values=[math.sqrt(sum(math.dist(a,b)**2 for a,b in zip(path,v['path']))/32) for v in c['templates']]
        score.append((min(values),label,c['limit']))
    score.sort()
    (best,label,limit),(second,*_)=score[:2]
    return label if best<=limit and (second-best)/max(second,1e-12)>=model['min_margin'] else None
models=[json.loads((t/'casebook'/name).read_text()) for name in ['before.json','after.json']]
stored=json.loads((t/'transfer.json').read_text())
assert [m['sha256'] for m in models]==[stored['model_before'],stored['model_after']]
writers,trans,n=set(),Counter(),0
with zipfile.ZipFile('/workspace/prep003/gesture-xml.zip') as z:
    for name in z.namelist():
        m=re.fullmatch(r'xml_logs/s(09|10|11)/(?:fast|medium|slow)/([a-z_]+)[0-9]{2}\.xml',name)
        if not m: continue
        node=ElementTree.fromstring(z.read(name));writers.add(int(node.get('Subject')))
        path=normalize([(int(p.get('X')),int(p.get('Y'))) for p in node.findall('Point')])
        labels=[classify(path,m['model']) for m in models]
        if labels[0]!=labels[1]: trans[(m[2],*labels)]+=1
        n+=1
assert n==1440 and writers=={9,10,11}
assert trans=={('arrow',None,'arrow'):24,('arrow','arrow',None):1,('pigtail',None,'arrow'):3}
print('raw lengths 5 -> 5, same-ID 5 -> 3 rejected; six out-of-range requests rejected')
print('independent saved-model classification;',n,'strokes;',sorted(writers),'; changes',dict(trans))
PY
```

Observed output, with all assertions passing.

```text
raw lengths 5 -> 5, same-ID 5 -> 3 rejected; six out-of-range requests rejected
independent saved-model classification; 1440 strokes; [9, 10, 11] ; changes {('arrow', None, 'arrow'): 24, ('pigtail', None, 'arrow'): 3, ('arrow', 'arrow', None): 1}
```

## SHA-256 fingerprints

```text
72cea23e39a40c755c2eea58757c86677de9c81fde090760f0280fd99d4df70c  demo.py
fc1962faf22f7d56b50018c1b5a849e48cbce9f9ea69b58e340de4698efaab18  evaluate.py
d9b9e59ffe87c0c25b468df15ba23f271f8a8b5564aaf972a51ea6f0a0103a6e  folio.py
6c191291091ba89a8359661bf717a1e1adeaab9cf2de9faad3fb5192e926ea09  recognizer.py
d94252dd34e5fca9dfc50e8a06c86e4eac41da94e21540f196a7c0fb2b178128  replay.py
d6f0b5512e8c67ffa50ff68b9af2ea921487a230c60c6a8c7fc775c4cd9da49e  test_folio.py
63bf1443bbf63c1ca3f892f6cbb4e018baac1c2336a63b434db6852b05bc22a9  transfer.py
c62fab766dab5877a538bf95396ad01af46f89b3d47b326211297d1366e2c90c  README.md
00adb656d1df7036376875816848f275a77ec3df889e423526607b2a11bf0332  evidence/uw-transfer.json
74a417d6bb1e651f572a7a87de7d71ca4578c0be480b521990e762fc6df6b4e1  evidence/uw-results.json
e65d71bf878eb6ebdaf835dd81dccaf28c5ae365541b53bfeeeae74397a286ac  evidence/uw-session.json
c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6  gesture-xml.zip
```
