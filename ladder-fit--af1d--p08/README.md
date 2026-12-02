# Ladder Fit · 从抽屉里选一对分压电阻

假定电源约 5 V、负载标称 100 kΩ。手头有几批外观相同的 12 kΩ 和 18 kΩ 电阻。要把输出保持在 1.87 ± 0.04 V，普通 1% 料和 0.1% 精密料能不能混用？Ladder Fit 检查实际库存中的每一种装法，将电源、两臂和负载的独立变化一起计入；库存附带耗散上限时，还会检查上下臂在连续容差区间的热余量。

## 运行样例

需要 Python 3.10 或更新版本，只用标准库。在本项目目录运行：

```bash
python3 ladder_fit.py examples/bench.json examples/drawer.csv
python3 ladder_fit.py examples/bench.json examples/drawer.csv --limit 2 --json
python3 ladder_fit.py examples/tight-budget.json examples/drawer.csv
python3 -m unittest discover -s tests -v
```

第一条命令从 33 种可装配的有序组合中选出唯一合格的 **P18K 上臂、P12K 下臂**。标称空载为 2 V，接上负载后为 1.865672 V。边界为 1.831161–1.898157 V，最坏误差 38.839 mV，供电峰值 0.176815 mA。标称约 174.129 µA 的供电电流分为下臂 155.473 µA 和负载 18.657 µA。

第三条命令将供电上限从 0.2 mA 收紧到 0.1 mA，33 种装法均失败。唯一满足电压要求的装法仍超预算 0.076815 mA。输出同时列出只超电压、只超电流和两项均超的数量；当库存连两只电阻都配不出来时会给出单独提示。退出码 0 表示有解，1 表示该库存与规格组合无解，2 表示输入或命令错误。JSON 报告可用 shell 重定向保存。见[台架运行结果](evidence/bench-report.json)。

## 放入自己的库存

[库存样例](examples/drawer.csv) 每行对应一个可追溯料号或料盘。列名依次为 `sku,ohm,tol_pct,qty`（也可重排）。阻值以 Ω 输入，1% 写为 1，数量为非负整数；0 库存会跳过。精度或批次不同的电阻分配不同料号。两个位置使用同一料号需要至少两只，所有候选都是独立的单台装配方案。

可选第五列 `max_mw` 为每个料号在设计环境下允许的最大连续耗散，单位 mW。采用此列时每行均需正值。请根据实际封装、温度、焊盘和降额要求填入允许值。没有这列时仍输出计算得到的功耗峰值、见证及 `power_rating_check=unspecified`，此时合格仅表示满足电压、电流条件。

复制[设计规格](examples/bench.json)，修改下列五个字段。所有数值使用十进制，不附单位后缀。解析器支持最多 32 位有效数字、十进制指数绝对值最多 80。

| 字段 | 单位和含义 |
|---|---|
| `vin_v` | 正直流电源的固定值或 [最低, 标称, 最高]，单位 V |
| `load_ohm` | 输出到地的电阻，Ω；相同三元格式。整项为 `null` 表示开路，区间上端也可写 `null` |
| `target_v` | 期望的正输出电压，V |
| `max_error_v` | 任意工况的最大绝对允许误差，V，允许为零 |
| `max_source_ma` | 流过上臂的最大允许电流，mA，允许为零 |

接线为电源 → 上臂 R1 → 输出节点；下臂 R2 和负载 RL 均从节点接地。电源及负载的标称值可以偏离区间中点。若外部电阻的实际范围未知，结果取决于填入的假设。

## 计算和判据

令 B = R2 ‖ RL，开路时 B = R2。节点电压是 Vin × B / (R1 + B)，电源电流是 Vin / (R1 + B)。在正值区间，B 随 R2 和 RL 单调增大，由此直接得到三个可能互不相同的见证工况。

| 报告项 | Vin | R1 | R2 | RL |
|---|---|---|---|---|
| 最低输出 | 低 | 高 | 低 | 低 |
| 最高输出 | 高 | 低 | 高 | 高 |
| 最高电源电流 | 高 | 低 | 低 | 低 |

每个候选都须同时满足输出区间完全落在目标带内、峰值供电电流不超过预算。边界相等可通过。对合格候选先最小化两端相对目标的最坏绝对误差，再最小化峰值供电电流，最后按上、下臂料号排序。十进制输入以有理数计算及比较，仅在生成文本和 JSON 时舍入数值。JSON 用数值呈现常规工程量；极少数超出非零有限双精度范围的量使用十进制科学记数法字符串。`--limit` 只限制展示条数，统计仍涵盖全部组合。`--json` 中的 `corners` 给出具体元件值和电源值，方便用台式电源和电路仿真器复查。

此模型适用于理想正直流电压源和被动电阻负载。在源内阻显著、温漂相关、二极管钳位或采样电容充电的电路中，应另行建模。允许连续耗散、耐压和布局仍需依据实际器件核对；本工具只检查所提供的连续耗散上限。

## 带额定功耗的夹具选型

```bash
python3 ladder_fit.py examples/fixture.json examples/fixture.csv
python3 ladder_fit.py examples/thermal.json examples/thermal.csv --json
```

第一组为 12 V 标称直流夹具，约 10 kΩ 的仪器输入与下臂并联。库存中有一只允许耗散 125 mW 的 620 Ω 电阻和两只允许 62.5 mW 的同阻值电阻。七种装法中仅有一种合格：大功耗件装在上臂。上下臂的标称功耗分别为 61.609 和 54.625 mW，最坏时为 65.751 和 58.321 mW。若只在标称点看功耗，会把小功耗件装在上臂也列为合格。输出保留各元件实际余量和取得峰值的元件、负载、电源值。[夹具输入](examples/fixture.csv) · [完整报告](evidence/fixture-report.json)

第二组放大了容易漏检的区间内部峰值。12 V、开路输出，一臂固定 1 kΩ，另一臂 1.05 kΩ ±10%，允许耗散 35.99 mW。被测臂在 945 Ω、1050 Ω、1155 Ω 时为 35.971214、35.978584、35.813761 mW，居中的 1000 Ω 却达到 36 mW。两个方向都单因功耗超限退出 1，JSON 的 `power.*.headroom_mw` 为 −0.01 mW；将允许值改为 36 mW 就会全部通过。这个刻意收紧的阈值用于检验连续优化。[反例输入](examples/thermal.csv) · [完整报告](evidence/thermal-report.json)

对于两臂各自的峰值，Vin 均取最大值。

- 固定 R1 时，R1 的功耗随下方并联等效电阻 B 减小而增加，所以先取 R2 和 RL 的下界。此时 P1 = Vin² × R1 / (R1 + B)²。在 R1 = B 处取峰值，若超出 R1 的公差区间则选最近端点。
- 固定 R2 时，P2 = Vout²/R2，随 R1 减小、RL 增大而增加。取 R1 下界、RL 上界后，拆下 R2，节点可等效为戴维宁源，内阻 Rth = R1 ‖ RL。峰值出现在最接近 Rth 的允许 R2 处，开路负载时 Rth = R1。

功耗、电压与供电电流的见证可以发生在不同工况。遇到额定功耗超限，`counts` 会区分仅功耗、功耗与电压、功耗与电流、三项同时超限。若存在满足电压和供电电流的装法但功耗均超限，`least_power_excess_within_voltage_current` 返回两臂中最大超额最小的装法。

## 实际需求和参照物

- 一位电池电压采样电路搭建者记录了仿真值 0.838935 V 和万用表读数约 0.513 V。回答用 7.88 V、4.7 MΩ 上臂、560 kΩ 下臂和假定 1 MΩ 表内阻得到约 0.56 V。用 `python3 ladder_fit.py examples/meter.json examples/meter.csv` 可复算空载 0.838935 V、带载 0.559149 V。该表的实际输入内阻未测得。我们的推断是，选型时应把测量负载作为显式输入，库存数量和容差可以随后加入同一个可重放的规格。[搭建者原帖](https://electronics.stackexchange.com/questions/542909/voltage-divider-returns-incorrect-voltage-reading)
- Galco 的示例在 10 V、两只 10 kΩ 和 100 kΩ 负载下给出 4.762 V，并显示负载分走 47.62 µA。由此保留带载、空载及支路电流；这里进一步联合计算负载区间和每个料号的实际精度，并对两臂连续区间求功耗上界。[Galco 计算器及示例](https://www.galco.com/engineering-calculators/voltage-divider-calculator)
- inteRFace 对默认 12 V 输入给出 24 kΩ / 9.1 kΩ 的 E24 组合，标称 3.299 V，1% 边界为 3.251–3.347 V。它说明最接近目标的标称值仍可能超出要求。本项目将最坏误差直接用于筛选与排序，并允许同阻值料盘具有不同精度和数量。[inteRFace 搜索与容差说明](https://interfacernd.com/tools/voltage-divider-calculator)
- TI Power Stage Designer 手册第 8 节对稳压器反馈分压器选 E 系列并考虑参考源容差；式 24、25 明确列出输出两端的电阻组合。本项目借用其列出可复核角点的表达方式，为被动带载输出重新推导单调方向，并另列电流见证。[TI 用户指南，第 15–16 页](https://www.ti.com/lit/ug/slvubb4b/slvubb4b.pdf#page=15)

以上参照基于公开页面及手册，复算和测试使用本项目的本地 CLI。

[验收约定](evidence/acceptance.md) · [评审处理和深化记录](evidence/revisions.md) · [测试及推导复核](tests/test_corners.py) · [许可证](LICENSE)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P08-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
