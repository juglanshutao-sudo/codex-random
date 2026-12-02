"""Offline end-to-end checks; no repository writes."""
import csv
import io
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from core import emissions, fingerprint, train
from decoder import decode
from evaluate import evaluation
from notary import observe

ROOT = Path(__file__).resolve().parent


def run(*args, code=0):
    p = subprocess.run([sys.executable, str(ROOT / "notary.py"), *map(str, args)],
                       capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == code, (p.returncode, p.stdout, p.stderr, args)
    return p.stdout


def brute_force(model, frames):
    """Independent enumeration checks exact HMM path AND all marginals."""
    labels = model["labels"]
    em = [list(map(math.exp, emissions(model, x))) for x in frames]
    mass = {}
    for path in itertools.product(range(len(labels)), repeat=len(frames)):
        q = model["initial"][path[0]] * em[0][path[0]]
        for t in range(1, len(path)):
            q *= model["transition"][path[t - 1]][path[t]] * em[t][path[t]]
        mass[path] = q
    total = sum(mass.values())
    winner = max(mass, key=mass.__getitem__)
    results = decode(model, frames)
    for t, row in enumerate(results):
        assert row["model_label"] == labels[winner[t]]
        for i, label in enumerate(labels):
            p = sum(q for path, q in mass.items() if path[t] == i) / total
            assert abs(row["posterior"][label] - p) < 1e-7


def verify():
    baseline = subprocess.check_output([sys.executable, "-B", ROOT / "baseline.py"], text=True)
    assert baseline == (ROOT / "evidence/v0.tsv").read_text()
    report = evaluation(ROOT)
    assert report == (ROOT / "evidence/v1.tsv").read_text()
    results = list(csv.DictReader(io.StringIO(report), delimiter="\t"))
    assert sum(r["gold"] == r["local"] for r in results) == 13
    assert sum(r["gold"] == r["sequence"] for r in results) == 14
    print("留出整句 3 首 / 16 格：局部 13，序列 14。逐格与阶段存档一致。")
    score = json.loads((ROOT / "data/draft.json").read_text())
    weights, source = observe(score)
    assert source[1] == [["c", 60, .75], ["d", 64, 1]] and weights[4] == [0.] * 12
    model = train(ROOT / "data/train.tsv")
    brute_force(model, weights[:3])
    assert decode(model, weights)[5:] == decode(model, weights[5:])
    print("216 条路径穷举验证最优路径及每格六个后验；跨格延音、静音重启通过。")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        params, doc, export = tmp / "model", tmp / "doc", tmp / "result.tsv"
        draft = ROOT / "data/draft.json"
        run("train", ROOT / "data/train.tsv", params)
        assert params.read_bytes() == (ROOT / "evidence/model.json").read_bytes()
        run("annotate", params, draft, doc)
        original = json.loads(doc.read_text())
        assert original["score_sha256"] == fingerprint(draft)
        assert original["model_sha256"] == fingerprint(params)
        assert [i+1 for i,r in enumerate(original["rows"]) if r["flags"]] == [2,6]
        run("annotate", params, draft, doc, code=1)
        run("correct", doc, 6, "B:dim", "--expect", "G:maj", "--reason", "B D F")
        reopened = run("show", doc, "--segment", 6)
        assert all(item in reopened for item in ["B:dim", "G:maj", "B D F", "k:47/1"])
        snapshot = doc.read_bytes()
        run("correct", doc, 6, "A:min", "--expect", "G:maj", "--reason", "stale", code=1)
        assert doc.read_bytes() == snapshot
        run("export", doc, export)
        assert export.read_bytes() == (ROOT / "evidence/annotations.tsv").read_bytes()
        assert run("show", ROOT / "evidence/review.json", "--segment", 6) == (ROOT / "evidence/reopened.tsv").read_text()
        for badscore in [dict(score, edges=[1, 1]), dict(score, notes=[["a", 0, 1, -1]]),
                         dict(score, notes=score["notes"] * 2)]:
            bad = tmp / "bad"
            bad.write_text(json.dumps(badscore))
            absent = tmp / "new"
            run("annotate", params, bad, absent, code=1)
            assert not absent.exists()
        changed = tmp / "extra.tsv"
        changed.write_text("piece\tchord_sequence\nnew\tB:dim@47,53,62 N@- B:dim@59,65,74\n")
        fresh = train(changed)
        assert fresh["labels"] == ["B:dim"] and decode(fresh, [weights[5]])[0]["model_label"] == "B:dim"
    print("从新进程训练、载入、改签、重开、导出一致；旧标签冲突、非法输入及新词表训练通过。")


if __name__ == "__main__":
    verify()
