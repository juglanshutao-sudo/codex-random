# 阶段记录

## V0 · 可证伪的原对偶算例

目标是确认定长动态规划的分子方向、势差方向以及上下界能在同一图上相合。实现了单分量精确 Karp 核心与独立的三环显式枚举，保存五条边、全部候选均值、顶点势及逐边剩余成本。[可执行实验](experiments/v0.py) · [原始结果](evidence/v0.json)

运行 `python -B experiments/v0.py` 得 −3/2、0、−1 三个环均值；DP 用 15 次扫描、5 次成功写入，返回 −3/2。势 [0,−7,−4] 给出剩余成本 [0,0,0,6,1]。V0 的环按固定图人工列举，只验证一个有环分量。

## V1 · 可交付的证书和基线对照

目标是覆盖任意分量、并列环、独立核验与异常证书。加入迭代 SCC、全图整数势、紧边 DFS、带 ID 的多重图输入和独立拓扑证书。独立基线枚举每条简单边环，求解、构证、核验分别计时。[求解器](solve.py) · [独立核验器](verify.py) · [精确枚举](experiments/baseline.py)

运行 `python -B -m unittest discover -s tests -v` 完成 7 组测试（含隔离检查器的子进程）。`python -B experiments/challenges.py` 记录 16 个拒绝原因及两类算法反例。`python -B experiments/study.py --output replay` 在 20,388 个基线样本及对应的两组权变换上完成核验，另有 12 次稀疏图计时。[原始数据](evidence/study/raw.csv.gz) · [验收结果](evidence/study/summary.json) · [反例输出](evidence/challenges.json)

适用范围为内存内可放下 DP 表的整数权有向多重图。稠密大分量、大位数图的吞吐量和与 C++ 库的性能差距仍未实测。已保留全部演示输入和复现实验命令，等待独立评审。

## V2 · 处理三方独立评审复现的两个缺陷

理论评审发现固定 g 的下标标签写反；理论、复现评审分别在两顶点自环及单顶点平行自环上复现了合法输入无法输出证书。方法评审核实 V1 的精确求值与枚举，并指出固定边序的规模结果缺少排列对照。第一轮基线 Git 提交为 `2659bff9db9743e1383b9a8bc3a96ab1e90dffec`。

修复后从所有有限原始比值动态求 `maximizing_k=[3,6]`，反例选用的 `selected_maximizing_k=6` 对应不存在的长度 2。两个 CLI 在各自进程启用任意长度十进制整数的输入与输出，保留原 JSON 数字契约。用平行与分离自环分别验证 4,300 位和 5,200 位权值；检查器读回证书，额外使用 Decimal 解析器逐值验证松弛精确等于 2D。仍保留实际文件、计算时间和可用内存的约束。[可执行边界复现](experiments/decimal_io.py) · [逐图证据](evidence/decimal/summary.json) · [修正后的下标数据](evidence/challenges.json)

## V3 · 将全图势传播限制在有必要重复扫描的分量

新增默认 `scc` 势算法，保留 `--potential-method global` 作同机基线。每个 SCC 局部收敛后只传递一次跨分量边，沿用原有全图整数势、紧边环及独立证书契约。[求解源码](solve.py) · [配对复现](experiments/edge_order.py)

27 个有序输入 × 2 种方法 × 4 次分别对照三个阶段，108 对证书完全一致。256 点逆序链的松弛扫描从 65,280 降到 255；逆序 8 点块链从 73,185 降到 1,823。分桶在顺序链上成本可见，256 点顺序链构证中位从 0.152 ms 增至 0.305 ms；把全图闭成一个强连通分量后，逆序仍须 65,280 次松弛。这些图均与解析势及逐边核验一致。原 20,388 图及其两种变换已用新默认算法重跑，原图精确结果和见证序列逐行一致。12 组单元及命令行测试覆盖多个前驱分量、长整数、单一分量退化等边界。[逐次扫描数和计时](evidence/edge-order/trials.csv) · [V1 原始对照](evidence/study-global-v1/raw.csv.gz) · [V3 原始结果](evidence/study/raw.csv.gz) · [逐行比对](evidence/small-comparison.json) · [测试记录](evidence/tests.txt)

当前计时只代表 CPython 3.12.14 及所列输入；单大 SCC 的最坏松弛复杂度仍为 O(nm)。可在新目录按 README 命令复算所有指标，或只携带核验器与解析器检验逆序链、块链、大环的已存图证。项目等待原独立评审复验。

## V4 · 修复证书边 ID 的 Unicode 字节交换

终审在孤立代理码点上发现两种结果。复现时，用合法的 ASCII JSON 转义给出 ID U+D800，原求解命令退出 1；U+DC80 则退出 0，却在标准输出写出非法 UTF-8，核验器无法回读。正常 emoji 已能读入。

求解器的证书和统计、核验器的成功和错误 JSON 现在统一按 ASCII 转义后直接写字节流，消除对进程标准流编码和 surrogateescape 的依赖。对 U+D800、U+DC00、U+DC80 和文字 emoji 🌍 分别测试默认标准流和 `PYTHONIOENCODING=utf-16`。8 种组合均通过真实子进程，经严格 UTF-8 解码检查原 ID 同时保留在环和松弛表中，验证器成功回放；再以含相同 ID 的重复字段触发错误并复核结构化错误及 ID。孤立代理仅支持通过 JSON 转义输入，输入文件本身仍须为 UTF-8。

专项运行 `python -B -m unittest discover -s tests -p test_unicode_cli.py -v`；完整运行 `python -B -m unittest discover -s tests -v`。13 组测试通过。每种 ID 的输出片段、松弛统计与错误保存在[交换记录](evidence/unicode-io.json)，对应[子进程回归](tests/test_unicode_cli.py)和[全套测试记录](evidence/tests.txt)。
