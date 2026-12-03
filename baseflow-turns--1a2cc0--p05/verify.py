"""Public CLI checks and independent reference-table cross-checks."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/"examples"/"difficult-run.csv"


def run(source, dest, *args, ok=True):
    cmd = [sys.executable, str(ROOT/"baseflow.py"), str(source), str(dest), *args]
    process = subprocess.run(cmd, capture_output=True, text=True)
    assert process.returncode == (0 if ok else 2), (cmd, process.stdout, process.stderr)
    return process


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def sample(path, dates):
    fields = "monitoring_location_id parameter_code statistic_id time value unit_of_measure".split()
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for day, value in dates:
            writer.writerow(["USGS-demo","00060","00003",f"2020-01-{day:02}",value,"ft^3/s"])


def check_phases(tmp):
    out = tmp/"all-phases"
    run(SOURCE, out, "--compare-phases")
    daily = read(out/"phase-daily.csv")
    summary = read(out/"phase-summary.csv")
    common = [r for r in daily if r["common"] == "True"]
    assert len(common) == 344 and len(summary) == 5
    assert all(r["common_total_ft3"] == "896290272.00" for r in summary)
    for offset, record in enumerate(summary):
        independent = tmp/f"shift-{offset}"
        run(SOURCE, independent, "--phase", str(offset))
        assert [d["base"] for d in read(independent/"daily.csv")] == [d[f"base_{offset}"] for d in daily]
        # Distinct denominator built from the observed flow on the intersected dates.
        ratio = sum(D(d[f"base_{offset}"]) for d in common) / sum(D(d["total"]) for d in common)
        assert ratio == D(record["common_bfi"])
    assert min(D(r["common_bfi"]) for r in summary).quantize(D("0.000001")) == D("0.465777")
    assert max(D(r["common_bfi"]) for r in summary).quantize(D("0.000001")) == D("0.475763")
    worst = max(common, key=lambda r: D(r["common_spread"]))
    assert worst["time"] == "2002-06-25" and D(worst["common_spread"]).quantize(D(".001")) == D("6.631")
    for name in ("daily.csv", "blocks.csv", "summary.json", "hydrograph.svg"):
        assert (out/name).read_bytes() == (tmp/"full"/name).read_bytes()
    print("实站 5 种起点已逐日与各相位单跑核对；344 个共有日期，BFI 范围 0.465777–0.475763。")

    raw = [13,11,2,5,10,3,4,9,13,2,2,3,1,1,4]
    source = tmp/"phase-input.csv"
    sample(source, enumerate(raw, 1))
    handout = tmp/"phase-hand"
    run(source, handout, "--block-days", "2", "--compare-phases", "--phase", "1")
    rows = read(handout/"phase-summary.csv")
    hand_days = read(handout/"phase-daily.csv")
    # Phase 0 anchors (3,2),(10,2); phase 1 anchors (6,3),(13,1).
    # On days 6..10 the measured sum is 31; the base sums are 10 and 85/7.
    assert [(r["first_supported"],r["last_supported"]) for r in rows] == [
        ("2020-01-03","2020-01-10"), ("2020-01-06","2020-01-13")]
    for r, expected in zip(rows, (D(10)/31, D(85)/217)):
        assert int(r["common_days"]) == 5 and abs(D(r["common_bfi"])-expected) < D("1e-25")
    assert read(handout/"blocks.csv")[0]["decision"] == "leading_partial"
    assert hand_days[2]["common_spread"] == ""
    assert [r["base"] for r in read(handout/"daily.csv")] == [r["base_1"] for r in hand_days]

    sample(source, enumerate(raw[:14]+[""]+raw[:14], 1))
    segmented = tmp/"phase-gaps"
    run(source, segmented, "--block-days","2","--compare-phases")
    g = read(segmented/"phase-daily.csv")
    for i in range(14):
        assert (g[i]["base_0"],g[i]["base_1"]) == (g[i+15]["base_0"],g[i+15]["base_1"])
    assert g[14]["supported_phases"] == "0"
    sample(source, enumerate([0,0,0,0,0,0,0], 1))
    run(source, tmp/"phase-empty", "--block-days","2","--compare-phases")
    assert all(r["common_days"] == "0" and not r["common_bfi"]
               for r in read(tmp/"phase-empty"/"phase-summary.csv"))
    run(source, tmp/"phase-invalid", "--block-days","2","--phase","2",ok=False)
    print("手算两相位共有期 BFI 为 10/31 与 85/217，缺段重置、缺支撑留空及相位越界均通过。")


def main():
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        out = tmp/"full"
        run(SOURCE, out)
        summary = json.loads((out/"summary.json").read_text())
        assert (summary["turning_blocks"], summary["supported_days"], summary["clipped_days"]) == (37,348,7)
        v0 = json.loads(subprocess.check_output([sys.executable, str(ROOT/"evidence"/"v0_probe.py")]))
        assert abs(summary["bfi"]-v0["bfi"]) < 1e-12
        days = read(out/"daily.csv")
        assert len(days) == 365
        for d in days:
            if d["base"]:
                assert abs(D(d["base"]) + D(d["quick"]) - D(d["total"])) < D("1e-23")
                assert D(d["total"]) >= D(d["base"]) >= 0
        assert len([d for d in days if "ESTIMATED" in d["qualifier"]]) == 2
        assert ElementTree.parse(out/"hydrograph.svg").getroot().tag.endswith("svg")
        print("真实站年 365 日；37 转折、348 有支撑日、7 限幅日；与独立 V0 的 BFI 差 < 1e-12。")

        published_totals = [561,598,715,754,491,1342,1662,1892,1212,608.2,490.44,500.4]
        published_max = [112,103,75,75,23,174,578,435,331,182,147,160]
        published_min = [11,14,14,14,15,16,20,20,15,5,0.66,2.1]
        months = defaultdict(list)
        for d in days:
            months[d["time"][:7]].append(float(d["total"]))
        for i, (_, values) in enumerate(sorted(months.items())):
            assert abs(sum(values)-published_totals[i])/published_totals[i] < 0.005
            assert abs(max(values)-published_max[i]) <= 0.5 and abs(min(values)-published_min[i]) <= 0.5
        print("12 个月发布总量与日值 API 总量相差 < 0.5%，月极值绝对偏差 ≤ 0.5 ft³/s。")

        src = tmp/"hand.csv"
        # Block minima 6, 2, 6, 4, 7; days 3 and 7 anchor interpolation 2 to 4.
        sample(src, enumerate([6,7,2,4,6,6,4,8,7,9], 1))
        run(src, tmp/"hand", "--block-days","2")
        hand = read(tmp/"hand"/"daily.csv")
        assert [D(d["base"]) for d in hand if d["base"]] == [D("2"),D("2.5"),D("3"),D("3.5"),D("4")]
        blocks = read(tmp/"hand"/"blocks.csv")
        assert [b["decision"] for b in blocks] == ["edge","turn","pass","turn","edge"]
        assert blocks[2]["minimum_day"] == "2020-01-05"
        print("手算两支点夹五日，逐日 2/2.5/3/3.5/4；平手最小值取早日。")

        sample(src, enumerate([8,2,6,4,10,'',9,3,11], 1))
        run(src, tmp/"isolated", "--block-days", "1")
        mixed = read(tmp/"isolated"/"daily.csv")
        assert mixed[7]["status"] == "turn" and mixed[7]["base"] == "" and mixed[7]["quick"] == ""
        counts = json.loads((tmp/"isolated"/"summary.json").read_text())
        assert (counts["turning_blocks"], counts["linked_turns"], counts["isolated_turns"]) == (3, 2, 1)
        assert 'Isolated turn: 2020-01-08' in (tmp/"isolated"/"hydrograph.svg").read_text()
        svg = (out/"hydrograph.svg").read_text()
        assert '2002-04-28' in svg and '578' in svg and '2002-03' in svg
        print("孤立支点、已配对支点和洪峰日期可在图与表中逐项追溯。")

        sample(src, [(1,1),(2,2),(3,1),(4,""),(6,2),(7,1),(8,2)])
        run(src, tmp/"gap", "--block-days","1")
        g = read(tmp/"gap"/"daily.csv")
        assert all(not d["base"] for d in g)
        assert g[3]["status"] == "missing_value" and g[4]["status"] == "missing_row"
        assert json.loads((tmp/"gap"/"summary.json").read_text())["segments"] == 2
        sample(src, [(1,0),(2,0),(3,0)])
        run(src, tmp/"zero","--block-days","1")
        assert json.loads((tmp/"zero"/"summary.json").read_text())["bfi"] is None
        run(SOURCE, tmp/"range","--start","2002-04-02","--end","2002-04-09")
        assert len(read(tmp/"range"/"daily.csv")) == 8
        check_phases(tmp)
        saved = (out/"summary.json").read_bytes()
        assert "already exists" in run(SOURCE, out, ok=False).stderr
        assert (out/"summary.json").read_bytes() == saved
        sample(src, [(1,1),(1,1)])
        run(src, tmp/"duplicate", ok=False)
        assert not (tmp/"duplicate").exists()
        sample(src, [(1,-1)])
        run(src, tmp/"invalid", ok=False)
        run(SOURCE, tmp/"absent","--station","NO_MATCH",ok=False)
        print("缺日独立切段、空值、无支撑、零流量、截取、重复/负流拒绝、失败不落盘均通过。")


if __name__ == "__main__":
    main()
