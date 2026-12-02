# Roll Inspect · 布卷验收图

检验员沿卷长记录疵点，收货员可从批次判定一路查回布边上的单个旗标。用 Python 3 标准库离线生成可打印的 HTML 和含精确分数的 JSON。直接打开[样例验收单](examples/packet/report.html)，第二卷的第 2 码同时有破洞和连续疵点，名义 6 分封顶为 4 分。

```sh
python3 roll_inspect.py examples/lot.json examples/defects.csv --contract examples/contract.json --out receiving-27
python3 -B -m unittest discover -s tests -v
```

打开 `receiving-27/report.html`，在浏览器中打印为 A4。报告首页供采购复核，每卷另起一页记录门幅、疵点图、原测量值、逐码扣分和签名栏。把完整输出目录交给复核员。每次导出使用新的目录名，保留前一份签单。成功生成报告返回 0，包括“拒收”结果。输入或输出失败返回 2，并给出字段或 CSV 行号。

## 录入自己的布卷

1. 复制[批次清单](examples/lot.json)，注明已检卷号、检查员和三类单位。支持 `yd`、`in`、`m`、`cm`、`mm`。卷长和疵点坐标从卷头零位连续测量，卷头即已检起点。每段填写累计终点 `end` 和实测可用门幅 `width`。末段终点即实检长度。
2. 在[现场 CSV](examples/defects.csv)一行录入一个应计分的疵点。卷内 ID 唯一。`at` 是卷长读数，`across` 是距左边的读数。点状 `mark` 和破洞 `hole` 填最长尺寸 `size`，连续 `run` 填终点 `to`，坐标从起点算起并排除终点。点状缺陷按旗标所在码归属。跨段连续疵点在每段都须处于可用门幅内。零疵点卷只录卷信息，CSV 可只有表头。
3. 用双方核准的条件修改[合同文件](examples/contract.json)。`hole_rule` 可选 `always_four` 或 `split_25mm`（25 毫米及以下计 2）。`continuous_rule` 可选 `four_per_touched_yard` 或 `four_once`（在起点计一次）。点状普通疵点按英寸精确的 3 / 6 / 9 闭上界分档。每个线性码最多 4 分，末尾零头沿用同一上限。限制均以每 100 平方码为单位，恰等于阈值时接收。
4. 在报告中按编号和原始坐标找到布上的疵点，复核逐码合计与封顶差额，并签署处理意见。批次分数为 `100 × 总实记分 / 总实检面积`。批次超限拒收，批次达标且某卷超限则列出隔离卷并要求复检。报告中的分数按显示精度四舍五入，判定使用精确分数。示例阈值与批次复检流程为演示协议，实际签单前须与买卖双方协议一致。

## 公开对照

V-Trust 的示例为 120 码 × 45 英寸，五个 1 分、三个 2 分、一个 3 分、两个 4 分，共 22 分。面积 150 平方码，精确得分 44/3，网页显示 14.66，本工具显示 14.6667。样例位置为补充的虚构测量数据。[公开算例](https://www.v-trust.com/en/our-services/inspection-standards/other-reference-standards)

第二卷以米和厘米记录，前 10 码宽 36 英寸，后 10 码宽 54 英寸，合计 25 平方码。连续疵点跨 [1,3) 码，第一受影响码还有一个 25 mm 的洞。两码各计 4 分，总计 8 分。批次面积 175 平方码、总分 30，得 120/7 ≈ 17.1429。若直接平均两卷得分会得到 23.3333。

[需求、参照与边界](evidence/research.md) · [试验、端到端与阶段记录](evidence/stages.md) · [精确机器结果](examples/packet/inspection.json)

## 比较候选合同

```sh
python3 roll_inspect.py examples/lot.json examples/defects.csv --contract examples/contract.json --compare examples/alternative-contract.json --out negotiating-27
```

同一批现场记录只读取一次。首页仍按 `--contract` 判定，末页列出双方规则的差异、各卷判定和被改变的线性码。示例候选将破洞一律计 4 分，连续疵点只在起点计 4 分。第二卷第 2 码名义分从 6 变为 8，封顶后仍为 4；第 3 码从 4 变为 0。该卷得分从 32 降到 16，批次从复检变为候选条件下可接收。CSV 中的旗标 ID 可直接对回两列扣分。[合同对照样单](examples/comparison/report.html) · [机器可读差异](examples/comparison/inspection.json)

图上的 G 编号表示一个小范围内的旗标组，引线指向实际记录位置。同一点的多处疵点共用编号，图例逐一列出 ID，原始坐标与测量值保存在观察表中。Chromium 的 A4 打印页眉显示批号、卷号或合同对照页标题，页脚显示页码。每卷签核框另带合同号、复核人和日期。[四页打印样本](evidence/sample-print.pdf) · [三处同点的实印图例](evidence/coincident-map.png)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
