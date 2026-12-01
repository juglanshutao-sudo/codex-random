# P03 独立复现与反例审查

审查版本 `c3a64ad007ba2fd3687d3b9f0d48584cbcee1e40`（V1）。从该提交用 `git archive` 单独导出项目。环境为 Linux 6.18.64 x86_64、CPython 3.12.14、标准库，默认十进制整数转换限制为 4300 位。

## 证据复现

从干净导出运行 `sha256sum -c evidence/v1.sha256`，六项匹配。`python -B -m unittest -q` 七项通过。运行 README 的桥测量示例，完整 JSON 逐字节相同。执行 `python -B weave.py study --out replay`，五个产物与 evidence/study 逐字节相同。得到 27 个网络、253 个支路及 253 个删边，H1 的 20 格与 26 个连通网络的不变量均通过。metrics.csv 的 SHA-256 为 `faafb59e38ffd0fb166af939c7ad7543a6670598d5e5d45948df3f921293c2f9`。

## 另一个解析参照

独立使用生成树／双分量森林枚举。每个子图权重等于边电导的乘积。在源所在连通分量计算“分开两终端的双分量生成森林权重总和／生成树权重总和”。用 random.Random(411) 生成 60 个 2–5 节点的多重图（0–8 条边，电阻取 1…7 除以 1…5），逐一比较完整图和每个单删图，283 次一致，包括 46 个开路。此参照没有使用节点矩阵、求逆或最短路。

另取完全图 K4，六条边均为 3/2 Ω。端点 s,t 的端电阻为 3/4 Ω，单路 3/2 Ω。删除边 st、任一有一个端点的边、两个内部节点间的边分别增加 3/4、3/16、0 Ω。内部边属于回路，其净电流为零。

## 阻断问题与复测

**中风险，合法输入无法导出报告，须修复后复测。** 两个节点、96 个并联电阻都在 README 的公开范围内。构造方法只需标准库：

```python
from math import gcd
import json
from pathlib import Path

rs, product, n = [], 1, 2**97 + 1
while len(rs) < 96:
    if gcd(n, product) == 1:
        rs.append(n)
        product *= n
    n += 2
edges = [[str(i), "s", "t", str(r)] for i, r in enumerate(rs)]
Path("range96.json").write_text(json.dumps(
    dict(nodes=["s", "t"], source="s", sink="t", edges=edges)))
```

阻值从 158456325028528675187087900673 到 158456325028528675187087901427，均为 30 字符、98 比特。默认环境执行 `python -B weave.py measure range96.json` 退出 2，标准输出为空，标准错误为 `weave: Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit`。独立并联公式 1/Σ(1/r) 得到端电阻的分母有 2776 位，删去第一边后增加量的分母有 5523 位。将阻值换为 2**97 以上的前 96 个素数也复现。故障发生在十进制输出阶段。

复测应在默认 CPython 3.12 环境和相同输入运行正常 CLI，得到有效 JSON 与 96 条删除记录，将第一条的 after_ohm、delta_ohm 和原值与并联闭式比较。应同时保留对过长输入、负值及重复 ID 的验证和 V1 的全部原始研究结果。

签署：`/root/science_repro`，2026-12-01 UTC。
