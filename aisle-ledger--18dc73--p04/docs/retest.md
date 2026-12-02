# P04 独立最终复验

**通过。** 2026-12-02，复验人 `/root/verify_research_final/p04_retest` 在 Linux、Python 3.12.14 重建了注册的全部 120 个订单条件。360 条路线及其非计时字段和归档逐项一致。三个 V1 评审涉及的行序、建图成本、横道反例和复现意见已逐项复查。[来源评审](review-sources.md) · [方法评审](review-method.md) · [复现评审](review-repro.md)

## 受审版本

V1 为 `0171a353bbe16ae5f6f86f3d2ca3ddcf9c62c266`。V2 坐标排序修正为 `e5d7eabb6859fead204a4e20f339cbf815af9847`，V3 配对分析为 `91e687fa9d6db2fba909863e8d970ee842f6d27d`。复验时仓库 HEAD 为 `b8e187f8c01d8f621f47a42b2e71cfa31cff3bcb`，该目录的实现与 V3 一致。预注册自 `1c945ec` 到 V1 的差异为空，登记文件的 Git blob 为 `99c62368a6a57cb79c77baf1273c881358621ac9`。

| 文件 | SHA-256 |
|---|---|
| V1 aisle.py | `8eb098c64a30d367197291cea667523ce368a8ab8c991a8f558deffdd24f375c` |
| V3 aisle.py | `ea5ac01e8f8ad9d08747ad57e52f9cb2c41a14cb4220794d1252bfdb7fb7bdcd` |
| experiment.py，V1 与 V3 同值 | `d1dea8a6bdef385db8349c1e700294cb04b39bcd164602e0308eef3216dc2026` |
| registration.md | `b115c8847bb1e48d18c83a94729b8fd1eca9b85646f13dc319cc9f633cd70a26` |
| evidence/experiment/raw.jsonl | `4f5ee07803978371cd28793724e7888a85cffc6c17688bc697e2a9e3e8d289fc` |
| V3 detours.py | `8f696d7e2442114cfaae5d45b05a7cf333e8f9816cb3b749189351430f230960` |

## 主结果与失败边界

以下命令从项目目录运行。V1 副本的三个协议哈希均返回 OK，四项测试通过。当前五项测试通过。V0 探针返回 `manhattan=2 walk=6`。

```sh
d=$(mktemp -d)
mkdir "$d/old"
git -C .. archive 0171a35:aisle-ledger--18dc73--p04 | tar -xf - -C "$d/old"
(cd "$d/old" && sha256sum -c evidence/protocol.sha256 && python -B -m unittest -v)
python -B evidence/v0_probe.py
python -B -m unittest -v
python -B experiment.py "$d/new"
python -B aisle.py evidence/experiment/worst-order.json > "$d/worst.json"
python -B aisle.py examples/short-order.json --method two-opt > "$d/short.json"
python -B aisle.py examples/unreachable.json
```

| 检验 | 本次实得值 | 冻结门槛 |
|---|---:|---:|
| H1，40 个十二点条件的平均超额下降 | 7.6165093977981355 个百分点 | ≥ 3 |
| H2，同组精确 / 2-opt 求解 CPU 中位数比 | 1152.7607153458 | ≥ 10 |
| H3，两端横道十二点未达最优 | 6 / 20 | ≥ 1 例 |

尾差最大的订单仍是两端横道、八点、种子 212。最近邻、2-opt、精确依次走 84、84、74 步。直接以“格子 × 已访点集合”为状态搜索也得到 74 步。短订单 2-opt 走 24 步。不可达样例退出 2，输出 `aisle: point 1 is unreachable from depot`。按下面的判据逐条比对原始结果，仅再生计时允许浮动。

```sh
python -B - "$d/new" <<'PY'
import json, sys
from pathlib import Path
from test_aisle import walking_oracle
def normalize(file):
    rows = [json.loads(s) for s in file.read_text().splitlines()]
    for r in rows:
        del r["build_cpu_ns"]
        for route in r["routes"].values():
            del route["cpu_ns"], route["median_cpu_ns"]
    return rows
base = Path("evidence/experiment")
fresh = Path(sys.argv[1])
orig, rows = [normalize(p/"raw.jsonl") for p in (base, fresh)]
assert orig == rows
four = [r for r in rows if r["n"] == 4]
assert all(r["brute_steps"] == r["routes"]["exact"]["steps"] for r in four)
assert (base/"worst-order.json").read_bytes() == (fresh/"worst-order.json").read_bytes()
print(len(rows), sum(len(r["routes"]) for r in rows), len(four),
      walking_oracle(json.loads((fresh/"worst-order.json").read_text())))
PY
```

四列实得值为 `120 360 40 74`，依次为匹配条件数、匹配路线数、全排列交叉核对数和最坏订单的直接搜索步长。

## 行序与 V2 修正

在导出的 V1 目录重跑方法评审的 Python 代码块，原序、逆序、坐标序分别有 0/0、46/28、34/18 个订单的最近邻 / 2-opt 距离发生改变。下述 CLI 对照固定 `middle / 8 / 219` 的坐标集合。每行三列依次表示最近邻、2-opt、精确的步数。

| 版本与选项 | 原序 | 逆序 | 坐标序 |
|---|---|---|---|
| V1 默认 | 60 / 60 / 60 | 72 / 66 / 60 | 72 / 66 / 60 |
| V3 默认 | 60 / 60 / 60 | 72 / 66 / 60 | 72 / 66 / 60 |
| V3 `--tie-order coordinate` | 72 / 66 / 60 | 72 / 66 / 60 | 72 / 66 / 60 |

```sh
python -B - "$d" <<'PY'
from experiment import case
from pathlib import Path
import subprocess, sys, json
tmp = Path(sys.argv[1])
obj = case("middle", 219, 8)
for script, args in [(tmp/"old/aisle.py", []), (Path("aisle.py"), []),
                     (Path("aisle.py"), ["--tie-order", "coordinate"])]:
    routes = []
    for picks in [obj["picks"], obj["picks"][::-1], sorted(obj["picks"])]:
        path = tmp/"example.json"
        path.write_text(json.dumps(dict(obj, picks=picks)))
        out = json.loads(subprocess.check_output([sys.executable, "-B", script, path, *args]))
        routes.append(out["routes"])
        if args:
            original = [obj["depot"], *picks]
            assert out["points"] == [original[i] for i in out["input_point_indices"]]
    print([[r["steps"] for r in plan] for plan in routes], routes[0] == routes[1] == routes[2])
PY
```

完整路线对象的三序相等判断依次为 False、False、True。坐标模式的回指索引在三份输入上都能定位原行。这一选项保证顺序可重现，个别订单仍可停在局部最优。

## 横道反例与总规划成本

`python -B detours.py > "$d/detours.json"` 后 `cmp "$d/detours.json" evidence/detours.json` 退出 0，SHA-256 为 `92638827156074c87cd3a315c2bfe0aff33b4f70699eb24d56eebb668c555294`。60 对中，最近邻缩短／持平／变长为 49／7／4，2-opt 和精确解均为 57／3／0。四个反例是八点种子 204（74→76）、208（72→76）、210（80→86），以及十二点种子 204（88→92）。原始主试验与这项事后配对分析分别留存。

在每个实例给两法都加上一次建图耗时，再求各自组中位数之比。归档的四、八、十二点结果分别为 1.015920、1.543406、16.168633。十二点只计求解时为 1219.925660；以此次重跑的原始行重算，含建图为 16.868835，只计求解为 1152.760715。重算入口为 `python -B -c 'from pathlib import Path; import sys; from detours import analyze; print(analyze(Path(sys.argv[1]))["cpu_ratio_exact_over_two_opt"])' "$d/new/raw.jsonl"`。这些数值未计输入解析、逐格轨迹展开、序列化和 I/O。

**适用范围。** 两张固定仓图共享 20 个种子，同种子的点数按前缀嵌套。这里的 CPU 比值针对通用 Held–Karp 与该 2-opt 实现，依赖机器和计时边界。Ratliff–Rosenthal 的专用算法未参加比较。真实订单分布、拥堵、仓库吞吐与超出 16 点的最优证书仍待测量。[登记与方法来源](../registration.md) · [归档与限制](../README.md)
