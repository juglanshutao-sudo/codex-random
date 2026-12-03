"""Run from the project root with Python 3.9+. Exercises the shipped command."""
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "examples/loc-ryj4339.json"
CARDS = ROOT / "examples/loc-synthetic-cards.csv"
HEAD = ["id", "local", "side", "title", "synopsis", "source"]


def cli(*args):
    result = subprocess.run([sys.executable, str(ROOT / "side_index.py"), *map(str, args)], capture_output=True)
    return result.returncode, result.stdout.decode()


def save(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, HEAD)
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows_of(out):
    return list(csv.DictReader(io.StringIO(out, newline="")))


with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    index = work / "cards.csv"
    row = dict(id="Q", local="1:00", side="", title='题,"甲"', synopsis="前\r后\n尾", source="卡 1")
    save(index, [row])
    for side, expected in (("A", "00:01:00"), ("B", "00:31:23")):
        rc, out = cli("witness", MANIFEST, index, "Q", side)
        w, = rows_of(out)
        assert rc == 0 and w["access"] == expected
        assert (w["candidate_status"], w["candidate_count"]) == ("ambiguous", "2")
        assert (w["fixed_entry"], w["fixed_side"], w["record_type"]) == ("Q", side, "hypothetical_witness")
        assert (w["title"], w["synopsis"], w["manifest_sha256"], w["index_sha256"]) == (
            row["title"], row["synopsis"], digest(MANIFEST), digest(index))
        print("witness", side, expected, w["record_type"], w["candidate_status"], w["candidate_count"], "hashes/text OK")
    save(index, [dict(row, local="30:23")])
    rc, out = cli("check", MANIFEST, index, "--out", work/"edge")
    assert rc == 1 and "None" not in out and "转录日志" in out and "30:23" in out
    print("first-row conflict", rc, out.splitlines()[:2])
    cards = rows_of(CARDS.read_text())
    rc, out = cli("check", MANIFEST, CARDS, "--out", work/"long")
    assert rc == 1
    intervals = json.loads((work/"long/review.json").read_text())["conflict"]["intervals"]
    # Independent complete assignments for the two catalogue sides. A legal
    # trajectory has a single cut; A-before-cut may have length zero or N.
    def feasible(block):
        secs = [sum(int(t)*m for t,m in zip(r["local"].split(":"), (60,1))) for r in block]
        for split in range(len(block)+1):
            labels = ["A"]*split + ["B"]*(len(block)-split)
            if all((not r["side"] or r["side"] == label)
                   and t < (1823 if label == "A" else 1060)
                   and (i == 0 or labels[i-1] != label or secs[i-1] <= t)
                   for i,(r,label,t) in enumerate(zip(block,labels,secs))):
                return True
        return False
    def span(w):
        return w["from_row"],w["to_row"]
    failed = [(a+1,b+1) for a,b in itertools.combinations_with_replacement(range(len(cards)),2)
              if not feasible(cards[a:b+1])]
    first_end = min(b for a,b in failed)
    first = max((a,b) for a,b in failed if b == first_end)
    width = min(b-a+1 for a,b in failed)
    shortest = [(a,b) for a,b in failed if b-a+1 == width]
    assert span(intervals["first_prefix_core"]) == first == (9,11)
    assert [span(w) for w in intervals["shortest_windows"]] == shortest == [(13,13),(15,15)]
    print("full interval oracle", len(cards)*(len(cards)+1)//2, "subranges,", len(failed),
          "infeasible; first shortest suffix", first, "all global minima", shortest)
    for a,b in [first,*shortest,(9,10),(10,11)]:
        save(index, cards[a-1:b])
        rc,_ = cli("check", MANIFEST, index)
        assert rc == (1 if (a,b) in failed else 0)
        print("isolated CLI",a,b,"exit",rc)
