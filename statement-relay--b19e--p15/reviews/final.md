# Independent final end-to-end review

Reviewer task `/root/reproduce` · 2026-12-02 UTC · frozen candidate `1c976f7eb7ba834e743cc08a645d27358f7731a7`

**Verdict.** Both original defects are fixed, the new FITID trace command passes end-to-end verification and SQLite replay remains deterministic across separate CLI processes. The project passed all 17 tests, including the independent exhaustive comparison on 512 three-node graphs, and its audit output matched the archived capture byte for byte.

I generated invalid DTSTART, DTEND and DTASOF inputs individually. Each was paired with a valid source in a single import. All returned 2 and the complete report remained byte-identical after each attempt. A graph with a↔b and b→c→d kept four IDs on hold but reported exactly a and b as cycle members. Strict reporting returned 3 while emitting its full JSON.

The corrected C-7 trace matched the two-account text artifact byte for byte. The fully scoped trace preserved the USD contributions −4.25 → −3.95 → −3.75. The P-9 text artifact matched exactly after import of the conflict. The missing-target trace retained evidence without computing financial changes. The four account filters, JSON and CSV formats, strict clean/held exit statuses, no-match status and saved source retrieval were exercised. Reimporting the four files in reverse order yielded a byte-identical full report. Read-only SQLite verification found four documents and integrity_check returned ok. All data used was synthetic. The claim covers the documented XML bank-statement subset and local single-database workflow.

## Frozen checkout and reproduction commands

From an empty scratch directory with Python 3.12.14. Numerical projects used NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8 where required.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-final-5
git archive 1c976f7eb7ba834e743cc08a645d27358f7731a7 statement-relay--b19e--p15 | tar -x -C /tmp/repro-b19e-final-5
cd /tmp/repro-b19e-final-5/statement-relay--b19e--p15
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/repro-final-mpl XDG_CACHE_HOME=/tmp/repro-final-cache
python3 -B -m unittest discover -s tests -v
python3 -B tools/audit_demo.py > audit.txt
diff -u evidence/audit-v3.txt audit.txt
```

## Additional reviewer probe

Executed in the extracted directory, with each public CLI invocation in a fresh process.

```sh
python3 -B - <<'PY'
import csv, hashlib, io, json, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from tools.make_examples import row, statement
with tempfile.TemporaryDirectory() as temp:
    scratch=Path(temp)
    db=scratch/"review.sqlite"
    def call(*args,code=0):
        r=subprocess.run([sys.executable,"relay.py","--db",str(db),*map(str,args)],capture_output=True)
        assert r.returncode==code,(args,r.returncode,r.stderr)
        return r.stdout
    def report(): return call("report","--format","json")
    sources=sorted(Path("examples").glob("*.ofx"))
    call("import",sources[2])
    baseline=report()
    raw=sources[0].read_bytes()
    for tag,date,wrong in [("DTSTART","20260201","not-a-date"),("DTEND","20260210","20261301"),("DTASOF","20260210","20260230")]:
        f=scratch/(tag+".ofx")
        before=f"<{tag}>{date}</{tag}>".encode()
        assert before in raw
        f.write_bytes(raw.replace(before,f"<{tag}>{wrong}</{tag}>".encode(),1))
        call("import",sources[1],f,code=2)
        assert report()==baseline
    call("import",sources[0],sources[1])
    assert call("trace","C-7")==Path("evidence/trace-clean.txt").read_bytes()
    m=json.loads(call("trace","C-8","--bankid","000000001","--branchid","","--acctid","0001","--accttype","CHECKING","--format","json"))["matches"]
    assert len(m)==1 and [s["contribution"] for s in m[0]["revisions"]]==["-4.25","-3.95","-3.75"]
    assert call("report","--require-clean")
    call("import",sources[3])
    assert call("trace","P-9")==Path("evidence/trace-conflict.txt").read_bytes()
    assert call("report","--format","json","--require-clean",code=3)==report()
    assert len(list(csv.DictReader(io.StringIO(call("report","--format","csv").decode()))))==2
    call("trace","C-7","--branchid","absent",code=2)
    call("trace","NO-ID",code=2)
    orphan=json.loads(call("trace","MISSING","--format","json"))["matches"][0]
    assert orphan["issues"]==[{"code":"missing-target","ids":["MISSING"]}] and orphan["revisions"]==[]
    snapshot=report()
    call("import",*reversed(sources))
    assert report()==snapshot
    for src in sources:
        original=src.read_bytes()
        assert call("source",hashlib.sha256(original).hexdigest())==original
    with sqlite3.connect(db) as cn:
        assert cn.execute("pragma integrity_check").fetchone()==("ok",)
        assert cn.execute("select count(*) from documents").fetchone()==(4,)
    db=scratch/"cycle.sqlite"
    pairs=[("a","b"),("b","a"),("c","b"),("d","c")]
    f=scratch/"cycle.ofx"
    f.write_bytes(statement([("0001","USD",[row(k,"5",k,t,"REPLACE") for k,t in pairs],"0")]))
    call("import",f)
    h=json.loads(call("report","--format","json","--require-clean",code=3))["holds"][0]
    assert h["ids"]==["a","b","c","d"]
    assert [v["ids"] for v in h["issues"] if v["code"]=="cycle"]==[["a","b"]]
print("3 bad dates rolled back, cycle-only IDs a/b, both trace captures identical, filters/exit codes/CSV/JSON and 4 persistent originals verified")
PY
```
