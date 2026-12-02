# TurnWitness · 三点转向判定

<!-- batch-55f5-release -->
**V3 已验收。** 3,584 个主样本和 4,608 个压力样本均与独立符号判据一致。[已复验源码 54272e2](https://github.com/juglanshutao-sudo/codex-random/tree/54272e27534a07dad7ececbf408fdf831129845b/turn-witness--55f5--p02) · [methods 审查](../_lab/batches/20261201-55f5acddbf/reviews/P02-methods.md) · [replica 审查](../_lab/batches/20261201-55f5acddbf/reviews/P02-replica.md) · [scholar 审查](../_lab/batches/20261201-55f5acddbf/reviews/P02-scholar.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

输入平面上的 A、B、C 三点，检查沿 A → B 行进时 C 在哪一侧。坐标系的 y 轴向上。结果 +1 是左转，−1 是右转，0 是共线，重复的点也返回 0。程序同时给出普通浮点、始终精确、原始过滤器和带可逆缩放的过滤器四种结果。Python API 默认使用最后一种。

下面这两个乘积各约为 1.8 × 10¹⁶，却只差 1。普通浮点行列式把三点判为共线。过滤器识别到抵消并切换至整数计算，返回 −1。

```sh
python3 turnwitness.py 0 0 134217728 134217729 134217729 134217730
```

输出包含六个数的十六进制 binary64 表示，可以直接复制到同一命令中复验。十进制字符串和整数先按 Python 的 float 行为舍入。超过精度的坐标差异在进入谓词前可能已经消失。输入 NaN 或无穷值会产生输入错误。普通方法的中间结果为非有限数时，JSON 中的符号为 null。可用 `python3 turnwitness.py --help` 查看参数。

```python
from turnwitness import orient

sign, path = orient((0, 0), (1, 0), (0, 1))
assert (sign, path) == (1, "filter")
```

## 第一轮实验

研究问题是安全的快速判定在哪些输入上可以替代精确计算，以及额外检查何时更慢。一次实验取 7 组、每组 512 个三角形。固定协议使用独立解码 IEEE 754 位字段的有理数鞋带公式作标准答案，普通浮点、整数精确、过滤三组运行相同输入，并对每种方法轮换计时顺序。普通浮点的有限误判与非有限输出单独计数。每行最后三列是本机七轮中的单次调用耗时中位数，单位为 ns，计时不包括解析、生成或标准答案计算。

| 样本 | 回退数 / 512 | 普通误判 | 普通非有限 | 普通 | 过滤 | 整数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 均匀随机 | 0 | 0 | 0 | 453 | 1154 | 3868 |
| 行列式 ±1，近共线 | 512 | 512 | 0 | 488 | 3188 | 2257 |
| 次正规坐标 | 512 | 509 | 0 | 460 | 5396 | 4825 |
| 均匀坐标 × 2⁻⁶⁰⁰ | 512 | 512 | 0 | 492 | 5264 | 4642 |
| 均匀坐标 × 2⁻⁴⁴⁰ | 1 | 0 | 0 | 539 | 1155 | 4763 |
| 均匀坐标 × 2⁴⁴⁰ | 0 | 0 | 0 | 456 | 1078 | 4441 |
| 均匀坐标 × 2⁶⁰⁰ | 512 | 0 | 512 | 327 | 5122 | 4715 |

在声明范围内，两项预先规定的假设都获得支持。过滤与整数方法在这 3584 个输入上均与标准答案一致。均匀组全部走快速路径，过滤方法耗时约为整数方法的 30%。抵消组全部回退，过滤方法比直接整数计算多用约 41% 的时间。样本是构造的压力测试；这些比例不能推断真实地图、网格或 CAD 文件的错误率。运行环境是 x86-64 Linux，CPython 3.12.14，默认舍入模式。机器负载会影响计时。

## 混合输入何时值得过滤

独立评审从两个端点估算，近共线输入占约 75% 时，V1 过滤与始终整数的开销可能接近。我们实测了七种占比，每次 512 个输入，分别按族连续排列和固定种子打乱排列。每项轮换方法次序计时 11 轮。表中是两种方法单次耗时中位数之比，小于 1 表示 V1 过滤更快。

| 近共线比例 | 0% | 25% | 50% | 62.5% | 75% | 87.5% | 100% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 按族排列 | 0.31 | 0.40 | 0.83 | 0.82 | 1.04 | 1.31 | 1.67 |
| 打乱顺序 | 0.29 | 0.21 | 0.80 | 0.79 | 0.86 | 1.10 | 1.21 |

75% 时两种排列的中位数落在 1 的两侧。单机采样波动也可能影响差异，这组数据无法给出跨机器的单一切换点。14 种条件的回退数均等于实际近共线数量，所有符号与有理数标准答案一致。[逐轮计时与条件](evidence/v2-mixture.json)

## 缩放后的判定

原始过滤器遇到过大或过小的坐标差立即走整数路径。新方法在指数跨度许可时对六个原始坐标做精确的二次幂缩放，再次尝试同一误差界。命令行的 `normalized` 字段给出结果。`scaled-filter` 表示缩放后得到认证，`scaled-exact-cancellation` 表示仍需整数判定，`exact-range` 表示指数跨度过大。比较使用同一批原始数据、交替顺序的九次计时。

| 每组 512 个输入 | 原始整数回退 | 缩放版整数回退 | 原始 ns/次 | 缩放版 ns/次 |
| --- | ---: | ---: | ---: | ---: |
| 均匀 | 0 | 0 | 1131 | 1233 |
| 近共线 | 512 | 512 | 3072 | 3161 |
| 次正规 | 512 | 3 | 6967 | 6721 |
| × 2⁻⁶⁰⁰ | 512 | 0 | 5626 | 4387 |
| × 2⁻⁴⁴⁰ | 1 | 0 | 1104 | 1261 |
| × 2⁴⁴⁰ | 0 | 0 | 1123 | 1091 |
| × 2⁶⁰⁰ | 512 | 0 | 5373 | 5177 |

两个极端缩放族都从 512 次回退降到 0 次。对 3584 个主样本和 4608 个补充输入，两种过滤器都返回了与有理数标准答案相同的符号。补充检查使用原始位模式、重复点及缩放后近共线三角形的六种顶点排列。均匀组仍观察到计时差异，减少整数回退次数与缩短总耗时须分别判断。

输入 `0 0 0x1p1023 0 0x1p1023 0x1p-1074` 演示了随意缩放的风险。按最大值缩小后，最后的正坐标会下溢到零，而原三点应返回 +1。新方法检查指数跨度并走整数路径。[预定目标](evidence/scaling-plan.md) · [原始对照、压力检查和反例](evidence/v3-scaling.json)

## 复现

需要 Python 3.10+ 与使用逐步下溢、最近偶数舍入的 IEEE binary64 环境，仅依赖标准库。在本目录运行以下命令。

```sh
python3 evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
PYTHONDONTWRITEBYTECODE=1 python3 experiment.py > fresh.json
python3 -B mixture.py > mixed.json
python3 -B scaling.py > scaled.json
```

主样本指纹是 `35e1dab9dc9e2af9c93442ca2e97ced236fb84086a861909d37294473e9c79d0`。原始 JSON 包含每组符号分布、所有计时轮次、触发路径和首个分歧的十六进制坐标。可改变 `--seed`、`--count` 和 `--repeats` 进行补充试验。[固定协议](evidence/protocol.md) · [原始结果](evidence/v1-primary.json) · [命令行输出例](evidence/example.json)

## 范围、来源与责任

本项目由批次 P02 负责人开发。实现为本项目编写，样本由公开的确定性生成器产生，没有拷贝外部程序或数据。误差界按逐次舍入推导，二进制格式与运算假设、三个对照作品、功能差距见设计说明。项目关注数值表示与精确符号，未评测外部原生库、三维谓词或真实测量误差。[设计与对标](DESIGN.md) · [阶段记录](STAGES.md)

## 原创软件许可

下列 MIT 许可适用于本项目原创源码与配套软件文档。

```text
MIT License

Copyright (c) 2026 TurnWitness contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
