"""Independently check lag convention, score equality and published raw data."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from echo_lock import METHODS, estimate, scores


def cli(*args, ok=True):
    run = subprocess.run([sys.executable, "echo_lock.py", *map(str, args)], text=True,
                         capture_output=True, check=False)
    assert (run.returncode == 0) == ok, (run.args, run.stderr)
    return run.stdout


def main():
    rng = np.random.default_rng(772)
    n = 160
    ref = np.zeros(n)
    ref[22:-22] = rng.standard_normal(n - 44)
    for delay in range(-20, 21):
        obs = np.zeros(n)
        obs[22 + delay:n - 22 + delay] = ref[22:-22]
        assert estimate(ref, obs) == dict.fromkeys(METHODS, delay)
    print("通过：41 个已知有符号延迟，含两个搜索边界")
    for amplitude in (1e-309, 1e-160, 1e160, 1e308):
        pulse = np.zeros(40)
        pulse[[8, 13]] = amplitude
        assert estimate(pulse, np.roll(pulse, 3), 8) == dict.fromkeys(METHODS, 3)
    print("通过：从次正规数到接近浮点上限的脉冲，四个尺度均正确返回 +3")
    ref, obs = rng.normal(size=(2, n))
    idx, (raw, _) = scores(ref, obs, 20)
    expected = np.correlate(obs - obs.mean(), ref - ref.mean(), "full")
    error = np.max(abs(raw - expected[n - 1 + idx]))
    assert error < 1e-9
    print(f"通过：与线性直接求和的最大绝对误差 {error:.3g}")
    for bad in [np.zeros(n), np.full(n, .1), np.full(n, np.nan)]:
        try:
            scores(ref, bad, 20)
        except ValueError:
            pass
        else:
            raise AssertionError("indeterminate pair accepted")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        report = json.loads(cli("benchmark", "--out", tmp))
        assert report == json.loads(Path("evidence/v1.json").read_text())
        for name in ("trials.csv", "conditions.csv"):
            assert (tmp / name).read_bytes() == (Path("evidence") / name).read_bytes(), name
        with (tmp / "trials.csv").open() as source:
            rows = list(csv.DictReader(source))
        assert len(rows) == len({r["seed"] for r in rows}) == 2304
        primary = [r for r in rows if r["shape"] == "ar95" and r["snr_db"] == "8" and r["gain"] == "0.8"]
        def hits(method):
            return sum(abs(int(r[method]) - int(r["truth"])) <= 1 for r in primary)
        assert report["primary"]["delta"] == (hits("phat") - hits("raw")) / len(primary)
        subprocess.run([sys.executable, "confirmation.py", "--out", str(tmp)], check=True,
                       capture_output=True)
        for name in ("confirmation.csv", "confirmation.json"):
            assert (tmp / name).read_bytes() == (Path("evidence") / name).read_bytes()
        print("通过：16,384 对独立确认样本及配对区间逐字节复现")
        replay = json.loads(cli("replay", 17, 6, "--out", tmp))
        assert replay == json.loads(Path("evidence/case.json").read_text())
        for name in ("pair.csv", "peaks.csv"):
            assert (tmp / name).read_bytes() == (Path("evidence/case") / name).read_bytes()
        measured = json.loads(cli("estimate", tmp / "pair.csv"))
        assert all(measured[m]["samples"] == replay["echo"] == replay[m] for m in METHODS)
        (tmp / "bad.csv").write_text("ref,obs\n1,2\n1,x\n")
        cli("estimate", tmp / "bad.csv", ok=False)
    print("通过：2304 个唯一种子，18 格统计逐字节复现；主终点由逐例结果重算")
    print("通过：独立 CSV 入口复现强反射错锁；恒定、非有限和损坏输入被拒绝")


if __name__ == "__main__":
    main()
