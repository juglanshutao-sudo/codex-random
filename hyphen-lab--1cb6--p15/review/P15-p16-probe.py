"""Independent end-to-end evaluation, no imports from the subject."""
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

proj=Path(sys.argv[1]).resolve()
def cli(*args):
    return subprocess.run([sys.executable,"-B",str(proj/"hyphen_lab.py"),*map(str,args)],
                          capture_output=True,text=True,timeout=120)
def run(*args):
    r=cli(*args)
    assert r.returncode==0,(r.stdout,r.stderr)
    return r.stdout
def marks(s):
    word=""
    offsets=set()
    for c in s:
        if c=="-":offsets.add(len(word))
        else:word+=c
    return word.lower(),offsets
raw=(proj/"data/ushyphex.tex").read_bytes()
text=re.sub(r"%[^\n]*","",raw.decode("ascii"))
tokens=re.search(r"\\hyphenation\{([^}]*)}",text).group(1).split()
gold=dict(map(marks,tokens))
part={}
for w in gold:
    bucket=int.from_bytes(hashlib.sha256(("p15/group/"+w[:5]).encode()).digest()[:4],"big")%10
    part[w]="test" if bucket<2 else "dev" if bucket==2 else "train"
parts={s:{w for w,k in part.items() if k==s} for s in ["train","dev","test"]}
test=sorted(parts["test"])
train=parts["train"]
assert {w[:5] for w in train}.isdisjoint(w[:5] for w in test)
print("upstream corpus SHA256",hashlib.sha256(raw).hexdigest())
print("unique word partitions",{s:len(w) for s,w in parts.items()},"test/train shared first-five groups = 0")
pairs=[(w,v) for w in test for v in train if v==w+"s" or w==v+"s"]
print("cross-fold direct +s pairs:",len(pairs),sorted(pairs)[:5])

def counts(predict):
    tp=fp=fn=exact=0
    for w in test:
        pred=predict(w);truth=gold[w]
        tp+=len(pred&truth);fp+=len(pred-truth);fn+=len(truth-pred);exact+=pred==truth
    return (tp,fp,fn,exact,round(2*tp/(2*tp+fp+fn),5))
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    learned=d/"learned.json"
    run("train","--output",learned)
    shipped=proj/"data/model.json"
    assert learned.read_bytes()==shipped.read_bytes()
    print("fresh training == bundled model byte-for-byte",hashlib.sha256(learned.read_bytes()).hexdigest())
    result=json.loads(run("evaluate","--model",learned))
    pred=dict(marks(line.split()[0]) for line in run("predict",*test,"--model",learned).splitlines())
    pair_votes=collections.defaultdict(lambda:[0,0])
    for w in train:
        for i in range(1,len(w)):
            a=pair_votes[w[i-1:i+1]];a[0]+=i in gold[w];a[1]+=1
    def baseline(w):
        return {i for i in range(1,len(w)) if pair_votes[w[i-1:i+1]][0]*2>pair_votes[w[i-1:i+1]][1]}
    for key, fn in (("model",lambda w:pred[w]),("adjacent_majority",baseline)):
        row=counts(fn); expected=result[key]
        assert row==tuple(expected[k] for k in ("tp","fp","fn","exact_words","f1")),(key,row,expected)
        print(key, "(TP,FP,FN,exact,F1)",row)
    coined="quasiverdant"
    assert coined not in gold
    print("unseen",run("predict",coined,"--model",learned).splitlines()[0])
    taught=d/"personal.json"
    original=learned.read_bytes()
    run("correct","quas-iverd-ant","--model",learned,"--output",taught)
    assert learned.read_bytes()==original
    corrected=run("predict",coined.upper(),"--model",taught)
    assert corrected.startswith("QUAS-IVERD-ANT") and "人工" in corrected,corrected
    print("manual correction survives independent reload:",corrected.strip())
    poisoned=d/"tainted.json"
    run("correct",test[0],"--output",poisoned)
    blocked=cli("evaluate","--model",poisoned)
    assert blocked.returncode!=0 and "测试" in blocked.stderr,blocked
    print("held-out correction evaluation guard:",blocked.stderr.strip())
    for name,model in [("huge integer",dict(json.loads(learned.read_text()),weights={"bias":10**400})),
                      ("bad format",{"format":"bogus"}),("bad source",dict(json.loads(learned.read_text()),data_sha256="0"*64))]:
        bad=d/"bad.json";bad.write_text(json.dumps(model))
        q=cli("predict","badge","--model",bad)
        print(name,"exit",q.returncode,"traceback",("Traceback" in q.stderr),"stderr last line",q.stderr.strip().splitlines()[-1])
    clash=cli("correct","hy-phen","hyp-hen","--output",d/"conflict.json")
    print("conflict",clash.returncode,"published",(d/"conflict.json").exists())
    partial=cli("predict","prestidigitator","bad-word")
    print("invalid batch preceding stdout:",repr(partial.stdout))
