# 独立评审后的实验

## V2

三份评审均复现 V1，并各自给出有限反例。公共 API 的 `--budget` 输出添加忙时、空闲、按拍列出的空档与开行以及目标请求的服务、响应差。事件模拟器用连续服务记录求空档，并把各命令持续时间相加。复核器从零起每一拍按银行是否占用计数，连续空闲合成区间，而后按完整 JSON 数据核对。V1 原有的 `--json` 与默认文本仍可原样重建。

| 来源与可编辑输入 | FIFO 忙+闲=完工 | 命中优先 忙+闲=完工 | 观察哪项请求 |
|---|---|---|---|
| [理论评审](../reviews/theory-v1.md) · [late.json](../examples/late.json) | 24+7=31 | 16+19=35 | A3 均无等待，空闲保留的行不同，服务从 1 变为 5 拍。 |
| [方法评审](../reviews/method-v1.md) · [tail-c.json](../examples/tail-c.json) | 24+0=24 | 20+6=26 | q5 排队从 2 降为 0，因开行不同，响应却从 3 升为 5。 |
| [系统评审](../reviews/systems-v1.md) · [mid-idle.json](../examples/mid-idle.json) | 25+5=30 | 21+10=31 | 两者初始均空闲 5 拍；命中优先另在 [20,25) 空闲并保留 A。r4 请求 C 行。 |

从项目根运行：

```sh
python3 -B clock.py examples/late.json --budget --focus A3
python3 -B clock.py examples/tail-c.json --budget --focus q5
python3 -B clock.py examples/mid-idle.json --budget --focus r4
python3 -B clock.py examples/late.json --budget --json > late-check.json
python3 -B tickcheck.py examples/late.json late-check.json
python3 -B test_budget.py
```

4 项针对性检查核对三个完工时钟、初始关闭和空闲保留行、排队与响应的区分，并分别注入错误忙时、空闲时长和保留行。V2 解决的是同一给定输入如何导致不同忙闲分布。一份输入仍不能给出到达时刻改变后的胜负范围。[主例原始 JSON](late-budget.json) · [命令实录](late-demo.txt)

## V3

gem5 的控制器把候选命令是否能及时发出纳入选择；Kim 等分析了重排的干扰。二者提示要观察**什么时候**节省服务、什么时候这段时间会变成空闲。本实验保留三项文献/源码对照里确定的单银行模型边界，另对同一请求的每个候选到达拍各运行一次成对实验。[三项原始参照](references.md)

设 n 是非空输入的读请求数，H 是选中时的开行命中数。每项请求发一次 RD；首个未命中只发 ACT；其余未命中均需先 PRE 再 ACT。因此忙时满足

```text
busy = n·RD + (n−H)·ACT + (n−H−1)·PRE
Δfinish = Δbusy + Δidle = −(ACT+PRE)·ΔH + Δidle
```

差值方向始终为命中优先减 FIFO。公式依赖初始关闭、访问间保持开行、无刷新与抢占、同一命令成本恒定、最后不强制 PRE、单银行排他。每个扫描点都用成本公式复查忙时，并与独立周期复算器比对两份完整轨迹。

**手算翻转点。** 固定 late.json 的前五项，最后 A3 到达拍为 t，取整数 3≤t≤35。FIFO 的 A2 在 23 拍完成并留下 A，故最后完成于 max(23,t)+1。命中优先在 t≤5 时让 A3 趁 A 行开着读完，此后服务 B0、B1，整批第 12 拍完成。t≥6 时，B0 已在第 5 拍开始，一旦 B1 于第 11 拍完成，会保留 B 行；最后完成于 max(11,t)+5。这两个公式在 t=19 给出相同的 24 拍。把 PRE 单独从 2 改为 4，FIFO 前批完成于 31，命中优先于 13 保留 B，末批冲突需要 7 拍；邻拍 24/25/26 的完工差变为 −1/0/+1。第二组成本的复跑包含在 test_scan.py。

```sh
python3 -B arrival_scan.py examples/late.json A3 3 35
python3 -B arrival_scan.py examples/late.json A3 3 35 --csv
python3 -B test_scan.py
```

保存的 33 点原始结果和摘要均由公开 CLI 生成。[CSV](reversal.csv) · [区间摘要](reversal.txt) · [逐段公式与扰动测试](../test_scan.py)

扫描仅报告给定闭区间中的整数到达拍，其他请求、成本和输入序号保持原样。允许同时到达和到达次序改变。连续请求的推迟、现实硬件空闲关行策略、多银行命令重叠与课堂受益程度均未实测。
