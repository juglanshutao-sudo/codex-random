# P15 方法与实现独立终验

批次 `create_batch 20261202-9b6d7c`，非 Dot，评审任务 `/root/review_method`。冻结提交 `18e89b0cefd40a99f14346e6a7d6b970e8667be8`，项目子树 `0b9fcc6b5bd5f02ee1630264433e4487554d2e0c`。Linux x86_64 6.18.64，Python 3.12.14。按 git ls-tree 为全部 33 个文件核对 git hash-object，再复制到隔离目录运行。

## 六请求反例、预算和重放

```sh
python -B -m unittest -q verify test_budget test_scan
python -B clock.py examples/late.json --budget --json > mybudget.json
cmp mybudget.json evidence/late-budget.json
python -B tickcheck.py examples/late.json mybudget.json
python -B clock.py examples/tail-c.json --budget --focus q5
python -B clock.py examples/hot.json --json > old.json
cmp old.json evidence/hot-trace.json
python -B arrival_scan.py examples/late.json A3 3 35 --csv > replay.csv
cmp replay.csv evidence/reversal.csv
python -B arrival_scan.py examples/late.json A3 3 35 > replay.txt
cmp replay.txt evidence/reversal.txt
```

19 项测试全部通过，旧版热点轨迹、新版忙闲完整 JSON、33 行扫描 CSV 和边界摘要均逐字节复现。评审提供的 A@0、C@1、A@1、B@4、C@6、C@21 已作为 tail-c.json 发布。FIFO 忙 24、闲 0、完工 24；命中优先忙 20、闲 6、完工 26。q5 的等待 2→0，服务 1→5，响应 3→5。用户能在同一条 CLI 命令中复核当时的保留行及服务成本。late 的两组忙/闲/完工为 (24,7,31)、(16,19,35)，mid-idle 为 (25,5,30)、(21,10,31)。

分别对上述三个输入、两种策略的结果单独篡改 busy（加 1）、idle（加 1）、gaps（添上伪造区间 [0,1) 和保留行）。重新交回独立逐拍复核器，18/18 种损坏逐一拒绝。旧式无 budget 的双策略轨迹仍可复核。

## 转折点及外推边界

重算 late.json：A3 在含端点区间 [3,35] 移动。FIFO 的尾部完成时刻为 max(23,t)+1；命中优先在 t≤5 时为 12，此后为 max(11,t)+5。默认成本下 t=18、19、20 的完工差分别为 −1、0、+1，故 3–18 命中优先较早，19 平局，20–35 FIFO 较早。把 PRE 成本改为 4，24、25、26 三个相邻点给出相同的符号转换。

另对同一输入的六个 ID 轮流移位，覆盖 t=0…42、PRE=1/2/4/9。每个点仅替换目标 arrival；用另一套调度计算：从剩余请求重建当拍已到集合，以 (到达,输入序号) 或 (是否失配当前行,到达,输入序号) 取最小值，自初始关闭逐次累加服务长度和下一拍。核对全部 1032 组配对输出，每个策略的 hits、busy、idle、finish、目标 wait/service/response 七个读数均一致，四个策略差也逐项相符。另逐行核对 Δfinish=Δidle−(ACT+PRE)Δhits。PRE=1 时 A3 在 [3,35] 内的平局点变为 16，PRE=9 在该区间内没有平局点，故具体边界依赖成本及输入。

本次签署范围为项目定义的固定成本、无抢占、空闲保持开行的串行单银行。科学结果、验证器和原评审反例的修订通过。
