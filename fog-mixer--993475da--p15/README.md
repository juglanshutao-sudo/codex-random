# Fog Mixer · 湿空气绝热混合实验台

5 °C 和 35 °C 的两股空气都只有 80% 相对湿度。在 101.325 kPa、相等干空气流量下混合，出口却会起雾。先假设所有水都是蒸气，计算得到 20.331 °C、110.45% RH。再让一部分水凝结，出口达到 **21.478 °C、100% RH，每千克干空气携带 0.4851 g 液水**。在总干空气流量 1 kg/s 时，这相当于约 1.75 kg/h 的凝水。

Fog Mixer 为建筑环境学生和初入行的暖通工程师提供一个可核对的计算过程。修改两股或多股入口的温度、相对湿度、干空气流量及共同压力，即可比较全蒸气试算、实际平衡出口和两项守恒残差。

![三种压力下暖风干空气流量占比与凝水量；两端无雾，中间比例出现雾。](evidence/fog-window.png)

## 从算例开始

进入本项目目录，运行以下命令。求解、扫描和单元测试仅需 Python 3.10+ 标准库，开发时使用 Python 3.12。

```sh
python fog_mixer.py examples/rain-room.json
python fog_mixer.py examples/air-handler.json --json
python fog_mixer.py - --json < examples/rain-room.json
python demo.py
python demo.py --csv > sweep.csv
python -m unittest -v
```

按下面的格式保存入口，使用 `python fog_mixer.py 文件.json` 计算。相对湿度以百分数表示，`80` 代表 80%。每行只接受三个规定字段，共同静压只在顶层填写一次。

```json
{
  "pressure_kpa": 101.325,
  "streams": [
    {"temperature_c": 5,  "rh_percent": 80, "dry_flow_kg_s": 0.5},
    {"temperature_c": 35, "rh_percent": 80, "dry_flow_kg_s": 0.5}
  ]
}
```

| 输入或结果 | 单位与读法 |
| --- | --- |
| `temperature_c`、`pressure_kpa` | 干球温度 0–60 °C，共同绝对压力 50–120 kPa。 |
| `dry_flow_kg_s` | kg 干空气/s，至少两个入口。零流量可模拟关闭支路，至少一路有流量。若已知体积流量，用该入口每千克干空气的比容换算。 |
| `all_vapor_trial` | 所有水先保持气态所得的温度和 RH。超过 100% 提示发生凝结。 |
| `outlet` | 工况 `unsaturated`（未饱和）、`saturated`（刚好饱和）或 `fog`（饱和空气携液）。汽、液质量均以 kg 水/kg 干空气计，液水流率以 kg/s 计。 |
| `balance` | 总水流率（kg/s）和焓流率（kW）的入口、出口与差值，差值方向为出口减入口。气、液焓的基准均为每 kg 干空气。 |

CLI 默认输出摘要，`--json` 输出全部数值，可重定向保存；Python 中也可以 `from fog_mixer import mix`，将解析后的案例字典传给 `mix`。输入错误会告知出错字段并返回状态码 2。压力必须使用 kPa，湿空气总质量流量应先除以 `1 + W` 转成干空气流量。

## 怎样求出口

以 0 °C 的液水和干空气为焓的零点，温度 t 用 °C，压力 p 用 kPa，φ 取 0–1。理想气体分压力近似给出含湿量，气态焓 h 用 kJ/kg 干空气。

```text
pv = φ ps(t)                            W = 0.621945 pv / (p − pv)
h(t,W) = 1.006 t + W (2501 + 1.86 t)   h_liquid(t) = 4.186 t   [kJ/kg liquid]
fi = m_da,i / Σ m_da,i                 H = Σ fi h_i,  Wtotal = Σ fi W_i
```

若所有水留在气相，用能量平衡解出试算温度。实现采用显热加权的等价式以避免相近大数相减。检查该温度的饱和含湿量 Ws。低于饱和时可直接出结果。若超饱和，从试算温度到最暖的有效入口温度二分求解：

```text
vapor(t) = min(Wtotal, Ws(t))
liquid(t) = Wtotal − vapor(t)
h(t, vapor(t)) + liquid(t) × 4.186 t = H
```

在试算温度让过量蒸气凝结会降低计算出口焓。在最暖入口温度，所有入口的水都能容纳为蒸气，计算出口焓至少达到入口焓。该区间包含物理解；饱和含湿量随温度增加，在所给范围内平衡焓也单调增加。凝结释放的潜热使平衡温度高于全蒸气试算温度。等温同状态入口、调换次序、分流或按比例放大流量，都提供可直接验证的极限或不变量。数值分类仅在饱和含湿量约 128 个浮点间距内吸收舍入噪声。

边界条件为稳态、绝热、等压，入口只有气体，两相出口同温。采用常数比热、理想气体含湿量与纯液水的饱和蒸气压，省略增强因子、风机做功、管壁换热、结冰和成核动力学。凝水量是热力学平衡允许形成的液水流率，实际捕集量还取决于液滴分离装置。

## 可以复查的结果

- **公开图解题。** ASHRAE 例 4 将 4 °C 室外空气与 25 °C 回风混合。按题中比容将体积流量换成干空气流量，分别为 2/0.789 与 6.25/0.858 kg/s。用 PsychroLib 把第一股 2 °C 湿球温度换为 70.7395% RH。结果为 19.625 °C，与图解的 19.5 °C 相差 0.125 °C（本测试容差 0.2 °C）。[输入](examples/air-handler.json) · [输出](evidence/air-handler.json) · [ASHRAE 2025 Fundamentals，第 1 章例 4](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx)
- **饱和手算。** 300 K 饱和水汽压的公开校核值为 3.53658941 kPa。两股同温饱和空气在 101.325 kPa 混合，W 可手算为 0.621945 × 3.53658941 / (101.325 − 3.53658941)，任何流量分配均保持出口饱和、液水为零。另以 0 和 60 °C 的全干空气按 1∶2 混合检验精确的 40 °C 出口。[测试](test_fog.py) · [IAPWS-IF97，第 8.1 节表 35](https://iapws.org/public/documents/UWTF-/IF97-Rev.pdf)
- **调整风量会两次穿过饱和边界。** 对图中两股 80% RH 空气，每个压力分别扫描 101 个流量配比，再定位切换点。101.325 kPa 时，暖风干空气占比介于 9.390% 和 68.745% 之间才有液水。该 1% 步长网格上的最大值出现在 36%，为 0.6051 g/kg 干空气。三种压力、303 行的最大焓流残差约 4.2 × 10⁻¹³ kW。[逐行数据](evidence/sweep.csv) · [边界与峰值](evidence/sweep-summary.json)
- **独立计算对照。** 主程序使用 IAPWS-IF97 纯水饱和压、以温度为未知数。验证程序改用 PsychroLib 2.5.0 的 ASHRAE 物性，以液水质量为未知数，从能量方程显式反求温度，再解饱和平衡。144 个确定性工况覆盖范围端点和同温饱和，另有 400 个固定种子的 2–6 入口随机工况。544 例含 73 例有雾，最大温差 0.000582 °C，水汽比差 0.0703 g/kg，液水比差 0.000333 g/kg，RH 差 0.00493 个百分点。库对极干空气设有最小含湿量，完全干燥用前述解析测试另验。容差及逐例有符号差值均已保存。[对照原始数据](evidence/oracle.csv) · [容差和最大偏差](evidence/oracle-summary.json)

对照检验相同的理想气体与常比热近似，主要发现公式、单位、分相和实现错误。它不测量真实雾滴生成量。要复跑独立对照或重绘预览，可在独立环境安装以下可选依赖。

```sh
python -m venv .venv
.venv/bin/python -m pip install PsychroLib==2.5.0 matplotlib==3.10.8
.venv/bin/python v0_probe.py
.venv/bin/python oracle.py
.venv/bin/python oracle.py --csv > oracle.csv
.venv/bin/python plot_sweep.py
```

## 需求与工程参照

一名刚入行的 HVAC 工程师公开询问室外风和回风按比例求温度的公式如何从绝热混合推得。该问题直接记录了从近似公式追溯能量守恒的学习场景。从这条提问延伸，本项目展示试算、汽液分配和残差，让读者能自行检查不同湿度下直接平均温度会产生多大差异。公开讨论仅支持这个具体场景；没有进行用户访谈或采用率调查。资料查阅于 2026-12-01。[暖通工程师的原始问题](https://www.reddit.com/r/MEPEngineering/comments/sojtpo/where_did_the_mixed_air_temperature_formula_come/)

| 参照 | 借鉴与落实 |
| --- | --- |
| ASHRAE Fundamentals · Psychrometrics | 采用干空气基准、绝热混合例题、雾区汽液共温的定义。增加任意路数与两相焓流读数。[手册原章](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch01/f25_ch01_si.aspx) |
| IAPWS-IF97 | 实现第 8.1 节式 (30) 和表 34，使用表 35 的 300 K 基准点核对 MPa 到 kPa 的转换。[官方发布](https://iapws.org/technical-guidance/release/IF97-Rev) |
| PsychroLib | 其 SI 物性与单位明确，作为不同饱和曲线实现的验证基准。主程序独立实现液水反馈。[软件论文](https://joss.theoj.org/papers/10.21105/joss.01137) |

## 研发记录

负责人 `/root/p15`，类别 F，批次 20261201-993475da。本项目为工程教学工具。验收关注跨越饱和边界时的水与焓守恒、单位一致性、入口置换、已知手算、公开图解题与独立物性对照。

| 阶段 | 改动、证据和待核项 |
| --- | --- |
| V0 | 用 PsychroLib 探查同为 80% RH 的两股空气。全蒸气态 RH 达到 110.45%，两相焓方程在试算温度与暖侧温度之间成功变号。完成单例可行性验证，待覆盖真实入口和相界两侧。[最小探针](v0_probe.py) · [原始输出](evidence/v0.json) |
| V1 | 完成多路输入、错误处理、液水焓、逐项收支、风量扫描与独立属性计算。11 项测试包含 600 个随机守恒工况、分相边界的双侧扰动和实际命令行往返。等待独立评审，尚无实验室装置实测。[测试日志](evidence/v1-tests.txt) · [雾区完整输出](evidence/fog.json) |
