"""Compare exact counterexample identities with an independent rank enumerator."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
import spike

ROOT = Path(__file__).resolve().parent
transcripts = set()
for answers in spike.answers:
    # Two investigation orders exercise different sparse and complete records.
    for route in [range(9), (4,7,2,3,8,0,6,1,5)]:
        transcript = []
        for q in route:
            transcripts.add(tuple(transcript))
            transcript.append((q, answers[q]))
        transcripts.add(tuple(transcript))

records = sorted(transcripts)
digest = sha256()
counts = dict(proved=0, refuted=0, mixed=0)
for record in records:
    survivors = [i for i, answers in enumerate(spike.answers)
                 if all(answers[q] == left for q, left in record)]
    for charter in range(6):
        supporting = [i for i in survivors if charter in spike.charters[i]]
        counters = [i for i in survivors if charter not in spike.charters[i]]
        kind = 'mixed' if counters and supporting else 'refuted' if counters else 'proved'
        counts[kind] += 1
        digest.update((','.join(map(str,supporting))+'|'+','.join(map(str,counters))+'\n').encode())

js = r"""
const C=require('./council'), fs=require('fs'), crypto=require('crypto');
const records=JSON.parse(fs.readFileSync(0,'utf8'));
const ids=new Map(C.pool.map((p,i)=>[String(p),i]));
const digest=crypto.createHash('sha256');
for(const record of records){
  const log=record.map(([id,left])=>({id,left}));
  for(const charter of C.orders){
    const {supports,counters}=C.challenge(log,charter);
    digest.update([supports,counters].map(bucket=>bucket.map(w=>ids.get(String(w))).join(',')).join('|')+'\n');
  }
}
console.log(digest.digest('hex'));
"""
actual = subprocess.check_output(['node','-e',js],cwd=ROOT,input=json.dumps(records).encode()).decode().strip()
assert actual == digest.hexdigest(), (actual,digest.hexdigest())
print(json.dumps(dict(profiles=len(spike.valid),unique_transcripts=len(records),allocations=len(records)*6,
                      categories=counts,exact_ordered_witness_digest=actual),indent=2))
