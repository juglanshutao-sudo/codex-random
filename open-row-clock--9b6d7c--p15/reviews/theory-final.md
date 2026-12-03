# P15 问题与文献独立终验

**通过。** 评审者 `/root/review_theory`，2026-12-03。冻结提交 `18e89b0cefd40a99f14346e6a7d6b970e8667be8`，项目树 `0b9fcc6b5bd5f02ee1630264433e4487554d2e0c`。Linux x86_64、Python 3.12.14。从 git ls-tree 核对每份 blob，在 /tmp/theory-final15-9b6d7c 的项目副本执行以下测量。

## 模型与旧反例

有限、非空请求表共有 n 次 RD、n−H 次 ACT、n−H−1 次 PRE，其中 H 为命中数。原因是初次打开前银行关闭，后续每个未命中都从另一行开始。银行串行，空闲时保留上次读取的行，末尾无强制 PRE。在两策略的同一输入上，完工差等于空闲差减去 (ACT+PRE) 倍的命中数差。这个恒等式足以说明为何命中更多仍可更晚结束。Kim 等描述行命中优先以及重排干扰，Ramulator 和 gem5 还纳入命令就绪性。项目的固定成本、空闲区间和翻转时刻都来自本教学模型。[Kim 等，§II](https://people.inf.ethz.ch/omutlu/pub/bounding-memory-delay-in-multi-core_rtas14.pdf#page=3) · [Ramulator](https://raw.githubusercontent.com/CMU-SAFARI/ramulator/214f635845214adf030367939655d172ef0fed5f/src/Scheduler.h) · [gem5](https://raw.githubusercontent.com/gem5/gem5/9d368896ce119c17e1289dcbb18f33624724b843/src/mem/dram_interface.cc)

运行 `python -B verify.py`、`python -B test_budget.py`、`python -B test_scan.py`，分别通过 11、4、4 项。重做 `python -B arrival_scan.py examples/late.json A3 3 35 --csv` 并重开 CSV，与冻结的 33 个点逐字节相同。初评的 A3@30 反例已进入公共输入，FIFO 计 24 忙+7 闲=31，命中优先计 16 忙+19 闲=35。18、19、20 三个到达拍的末次完成差分别为 −1、0、+1。

## 自造的边界检验

另设 ACT=3、PRE=1、RD=2。请求依次为 A0@7、B0@8、B1@8、A1@9、B2@9、A2@10、A3@t，行取编号首字母。增加了起始空闲、更换成本，并使两组中各有同拍请求。按此数组制作 third.json 后执行 `python -B arrival_scan.py third.json A3 10 42 --csv`。在扫描的 33 个整数点上，把 CLI 输出与下列独立手算函数逐行比较。

FIFO 前六项于 38 拍完成并留下 A，末次完成恒为 max(38,t)+2。命中优先在 16 拍读完 A2；若 t≤16，A3 立即获选，末次完成于 28 拍。若 t≥17，B0 已获选，B 批次至 26 拍，末次完成于 max(26,t)+6。33 点全部吻合。t=16、17 的命中优先末拍为 28、32；t=33、34、35 的两策略完工差为 −1、0、+1，忙时差均为 −8，空闲差为 7、8、9。t=38、39 时 FIFO 从 40 转为 41，额外空闲稳定后差值停在 +4。此次同时检查了同拍派发的包含端点、两段空闲的端点和新的胜负翻转。结论限于给定工作负载、命令模型和扫描窗口。
