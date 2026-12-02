"""Reproducible solver oracle, independent paper readback and CLI round trip."""
from collections import Counter
from itertools import product
from pathlib import Path
from string import ascii_letters, ascii_uppercase
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import csv
import json
import random
import subprocess
import sys

from weft import search


def run(*args, code=0):
    p = subprocess.run([sys.executable, "-B", "quote_weft.py", *map(str, args)],
                       capture_output=True, text=True)
    assert p.returncode == code, (args, p.returncode, p.stdout, p.stderr)
    return json.loads(p.stdout) if p.stdout else p.stderr.strip()


def brute(d):
    slots = [[w for w in d["bank"] if w.startswith(c) and d["locks"].get(ascii_uppercase[i], w)==w]
             for i, c in enumerate(d["signature"])]
    quote = Counter(c.upper() for c in d["quote"] if c in ascii_letters)
    return sum(len(set(ws)) == len(ws) and Counter("".join(ws)) == quote for ws in product(*slots))


def read_paper(folder):
    edition = json.loads((folder/"edition.json").read_text())
    with (folder/"key.csv").open() as f:
        key = list(csv.DictReader(f))
    draft, words = edition["draft"], edition["answers"]
    expected = [c.upper() for c in draft["quote"] if c in ascii_letters]
    nums = list(range(1, len(expected)+1))
    assert [int(row["quote_number"]) for row in key] == nums
    assert all(row["revision"]==edition["revision"] for row in key)
    q = [None]*len(nums)
    a = [[None]*len(w) for w in words]
    for row in key:
        i = ascii_uppercase.index(row["slot"])
        j, n = int(row["answer_position"])-1, int(row["quote_number"])-1
        assert q[n] is None and a[i][j] is None
        assert words[i][j] == row["letter"]
        q[n], a[i][j] = words[i][j], expected[n]
    assert ["".join(row) for row in a] == words
    it = iter(q)
    assert "".join(next(it) if c in ascii_letters else c for c in draft["quote"]) == draft["quote"].upper()
    assert "".join(w[0] for w in words) == draft["signature"]
    for path, filled in [("answer.svg", True), ("worksheet.svg", False)]:
        root = ET.parse(folder/path).getroot()
        for zone in ("quote", "answer"):
            # SVG attribute names use literal hyphens.
            cells = root.findall(f".//{{*}}rect[@data-zone='{zone}']")
            assert sorted(int(c.get("data-number")) for c in cells)==nums
            glyphs=root.findall(f".//{{*}}text[@data-zone='{zone}']")
            got=[(int(c.get("data-number")), c.text) for c in glyphs]
            assert sorted(got)==(list(zip(nums,expected)) if filled else [])
    return {"cells":len(nums), "signature":draft["signature"], "revision":edition["revision"]}


def main():
    rng = random.Random(7112)
    oracle = []
    synthetic = ["A","AB","AA","BA","B","BAB","ABA","BB"]
    for i in range(100):
        pool = rng.sample(synthetic, rng.randint(2,8))
        words = rng.choices(pool, k=rng.randint(1,4))
        draft = {"format":"weft-draft/1","title":"Test", "quote":" ".join(words),
                 "signature":"".join(w[0] for w in words),"bank":dict.fromkeys(pool, "Test."),
                 "locks":{"A":words[0]} if i%3==0 else {}}
        if i%5==0: draft["quote"] += "A"
        count = brute(draft)
        got = search(draft)
        assert got["count_exact"] and got["count"]==count
        oracle.append(count)
    proof = {}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ("ember","shower"):
            src = Path("examples", name+".json")
            d=json.loads(src.read_text())
            result=run("make",src,work/name)
            assert result["count"]==brute(d)==1
            proof[name]=read_paper(work/name)
            run("check",work/name/"edition.json")
            run("export",work/name/"edition.json",work/(name+"-copy"))
            for f in (work/name).iterdir():
                assert f.read_bytes()==(work/(name+"-copy")/f.name).read_bytes()==(Path("editions")/name/f.name).read_bytes()
        free = run("solve","examples/ember.json","--unlock","A")
        assert free["count"]==3
        changed=run("make","examples/ember.json",work/"changed","--lock","A=MAMBA")
        assert changed["answers"]==["MAMBA","ACHE","SPREE","KEEP"]
        assert changed["revision"]!=proof["ember"]["revision"]
        read_paper(work/"changed")
        bad=json.loads((work/"ember"/"edition.json").read_text())
        bad["draft"]["bank"]["MACE"] += "!"
        (work/"stale.json").write_text(json.dumps(bad))
        stale=run("check",work/"stale.json",code=2)
        assert "revision" in stale
        empty=run("solve","examples/shortfall.json",code=1)
        assert "X" in empty["reason"] and empty["count_exact"]
        capped=run("make","examples/shower.json",work/"limit","--budget","1",code=3)
        assert not capped["count_exact"] and not (work/"limit").exists()
        assert "exists" in run("make","examples/shower.json",work/"shower",code=2)
        assert "initial" in run("solve","examples/shower.json","--lock","A=RUST",code=2)
    print(json.dumps({"oracle_seed":7112,"oracle_counts":oracle,"paper":proof,
                      "unlocked_ember":free,"relocked_ember":changed,"shortfall":empty,
                      "budget":capped,"stale_edition":stale,
                      "identical_reopened_exports":True},indent=2))


if __name__=="__main__":
    main()
