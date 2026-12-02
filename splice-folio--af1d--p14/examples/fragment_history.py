"""Compare indexed reverse provenance with independent flat per-character snapshots."""
import json
from pathlib import Path
import random
import sqlite3
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import folio


def experiment():
    rng = random.Random(1414)
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    original = "渡a🚊e\u0301" * 200
    folio.initialize(db, original)
    truth = {1: [(1,i) for i in range(len(original))]}
    heads = {"main":1}
    for iteration in range(240):
        name = rng.choice(list(heads))
        current = truth[heads[name]]
        if iteration % 20 == 0:
            fork = f"copy{iteration // 20}"
            folio.branch(db, fork, name)
            heads[fork] = heads[name]
        start = rng.randrange(len(current) + 1)
        end = min(len(current), start + rng.randrange(10))
        if iteration % 3 == 0:
            donor = rng.choice(list(truth))
            first = rng.randrange(len(truth[donor]) - 8)
            rev = folio.splice(db,name,start,end,donor=(f"r{donor}",first,first+8))
            inserted = truth[donor][first:first+8]
        else:
            inserted_text = "字" * rng.randrange(1,9)
            rev = folio.splice(db,name,start,end,text=inserted_text)
            inserted = [(rev,i) for i in range(len(inserted_text))]
        truth[rev] = current[:start] + inserted + current[end:]
        heads[name] = rev

    anchors = [(1, off) for off in range(0, len(original), 151)]
    inserted_origins = [row[0] for row in db.execute("SELECT origin FROM chunks WHERE origin>1 ORDER BY origin")]
    anchors.extend((origin,0) for origin in inserted_origins[::27])
    started = perf_counter()
    expected = [[ [i for i, identity in enumerate(snapshot) if identity == anchor]
                  for snapshot in truth.values()] for anchor in anchors]
    scan_seconds = perf_counter() - started
    started = perf_counter()
    actual = [[folio.source_positions(db, rev, *anchor) for rev in truth] for anchor in anchors]
    index_seconds = perf_counter() - started
    assert actual == expected, "reverse lookup diverged from per-code-point snapshot oracle"
    return dict(seed=1414, branches=len(heads), revisions=len(truth), anchors=len(anchors),
                stored_pieces=db.execute("SELECT count(*) FROM pieces").fetchone()[0],
                compared_results=len(anchors)*len(truth),
                flat_character_comparisons=len(anchors)*sum(map(len,truth.values())),
                locations_found=sum(len(positions) for anchor in actual for positions in anchor),
                flat_scan_ms=round(1000*scan_seconds,2), indexed_lookup_ms=round(1000*index_seconds,2))


if __name__ == "__main__":
    print(json.dumps(experiment(),indent=2))
