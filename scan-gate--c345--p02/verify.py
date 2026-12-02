"""Run proofs of mechanism, CLI checks, and regenerate both evidence stages."""
import csv
import itertools
import os
import subprocess
import sys
import tempfile
from array import array
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
import cachelab as lab

ROOT = Path(__file__).resolve().parent
V1 = ROOT / "evidence/v1"


def run(args, check=True):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, capture_output=True, check=check,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def rows(path):
    with path.open(newline="", encoding="utf-8") as src:
        return list(csv.DictReader(src))


def check_mechanism():
    assert array("Q").itemsize == 8
    for cap in (1, 2, 3):
        for trace in itertools.product(range(3), repeat=5):
            cache = lab.Cache(cap)
            # LRU 命中当且仅当上次访问后出现的不同键少于 cap。
            for i, key in enumerate(trace):
                history = trace[:i][::-1]
                expected = key in history and len(set(history[:history.index(key)])) < cap
                assert (cache.access(key)[0] == "hit") == expected
                assert len(cache.resident) <= cap
    gate = lab.Cache(2, 1)
    sequence = [gate.access(key) for key in (10, 11, 10, 10, 10)]
    assert [event[0] for event in sequence] == ["reject", "reject", "reject", "admit", "hit"]
    assert sequence[1][3] == 10 and sequence[2][3] == 11
    for width in (1, 8, 31):
        cache = lab.Cache(2, width)
        assert all(cache.access(key)[0] == "reject" for key in range(200))
    print("PASS  729 LRU 短轨迹、单槽碰撞、一次性扫描、定宽历史槽")


def check_sweep(path):
    raw = rows(path / "raw.csv")
    assert len(raw) == 1512
    groups = defaultdict(set)
    for r in raw:
        def num(k):
            return int(r[k])
        assert num("hits") + num("misses") == num("requests")
        assert num("admissions") + num("rejections") == num("misses")
        assert num("evictions") <= num("admissions") and num("collisions") <= num("rejections")
        assert num("budget") == num("modeled_bytes") + num("unused_bytes")
        assert num("modeled_bytes") == num("entry_bytes")*num("capacity") + num("history_bytes")
        assert num("unused_bytes") >= 0
        groups[tuple(r[k] for k in lab.INFO)].add(r["policy"])
    assert len(groups) == 180
    assert all(s == {"lru", "matched_lru", "gate"} for s in groups.values())
    diff = rows(path / "paired.csv")
    primary = [r for r in diff if (r["entry_bytes"], r["history_slots_spec"], r["scan_keys"], r["phase"])
               == ("128", "64", "192", "recovery")]
    assert len(primary) == 4 and all(int(r["gate_hits"]) > int(r["lru_hits"]) for r in primary)
    bursts = [r for r in diff if r["phase"] == "pairs"]
    assert len(bursts) == 36
    assert all(2*int(r["lru_hits"]) == int(r["requests"]) and int(r["gate_hits"]) == 0 for r in bursts)
    print("PASS  180 套成对配置、计数和字节恒等式、预定主终点与双访问反例")


def main():
    check_mechanism()
    assert run(["evidence/v0/check.py"]).stdout == (ROOT / "evidence/v0/steps.csv").read_bytes()
    assert run(["cachelab.py", "demo"]).stdout == (V1 / "demo.txt").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        run(["sensitivity.py", "--out", out / "sensitivity.csv"])
        assert (out / "sensitivity.csv").read_bytes() == (ROOT / "evidence/sensitivity.csv").read_bytes()
        import sensitivity
        baseline = lab.make_trace("scan", 7, 64, 192)
        changed = sensitivity.renamed(baseline, True)
        mapping = dict(zip((k for _, k in baseline), (k for _, k in changed)))
        assert len(set(mapping.values())) == len(mapping)
        assert all(mapping[k] == k for k in mapping if k >= 32)
        assert len({lab.slot_for(mapping[k], 64) for k in range(32)}) == 1
        trace = out / "generated.csv"
        run(["cachelab.py", "generate", "scan", trace, "--seed", 7])
        generated = lab.read_trace(trace)
        assert generated == lab.make_trace("scan", 7, 64, 192)
        run(["cachelab.py", "benchmark", "--out", out])
        check_sweep(out)
        for filename in ("paired.csv", "raw.csv"):
            assert (out / filename).read_bytes() == (V1 / filename).read_bytes()
        result = run(["cachelab.py", "replay", V1/"example.csv", "--budget", 384, "--history-slots", 8,
                      "--out", out])
        assert result.stdout == (V1 / "example.txt").read_bytes()
        for filename in ("steps.csv", "paired.csv", "raw.csv"):
            assert (out / filename).read_bytes() == (V1 / "example-output" / filename).read_bytes()
        for content in ("phase,key\n", "phase,key\np,-1\n", f"phase,key\np,{lab.EMPTY}\n", "x,y\np,1\n"):
            trace.write_text(content)
            assert run(["cachelab.py", "replay", trace, "--out", out], check=False).returncode != 0
        assert run(["cachelab.py", "replay", V1/"example.csv", "--budget", 32, "--out", out],
                   check=False).returncode != 0
    print("PASS  V0/V1 逐字节再现、外部 CSV 正常及无效输入、容量下限")


if __name__ == "__main__":
    main()
