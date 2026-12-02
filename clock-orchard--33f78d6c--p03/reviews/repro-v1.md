# P03 · Clock Orchard 独立复现与反例审查

审查者为独立复现代理 science_repro。待审代码为 V1 提交 `3565899872cb7901187c07f7810504dc7453df13`。从该提交用 `git archive` 导出独立副本。环境为 Linux x86-64、CPython 3.12.14；核心实验使用标准库。核对可选绘图时使用 Matplotlib 3.10.8。

## 实际复现

在导出的根目录执行下列命令。7,680 个时间戳、40 个查询、384 行试验及统计 JSON 均与随附数据逐字节相同，包含 gzip 文件头。以每次试验的拟合直线及独立读取的查询真值回算所有 MAE，最大差值为 0 ms。6 项测试通过。对重新生成的 trials.csv 用独立目录中的 plot_results.py 重画，PNG 也逐字节一致。

```sh
python -B clock_orchard.py experiment ../fresh-p03
diff -qr evidence ../fresh-p03
python -B -m unittest -v
python -B clock_orchard.py fit example.csv --method ts --query-s 35
python -B clock_orchard.py fit example.csv --method ols --query-s 35
```

示例查询给出 TS 35.126400 秒、OLS 35.136400 秒。稀疏延迟下 TS 胜 64/64，逐种子误差比中位数为 0.00994481。24/40 单方向延迟下 TS 的中位 MAE 为 49.728299 ms，OLS 为 29.932738 ms。以上均符合冻结协议。anchors.csv.gz 的 SHA-256 为 `2a9c76e1b76836048bfdb8b9c2120c781b1b2ff2675b4195fa9ece82d1386c8f`。

## 新反例 P03-R1

同样改动 40 条标记中的 24 条，引入 12 个 +50 ms 和 12 个 −50 ms 的对称扰动，其他 16 条保持真值。去掉额外随机抖动以隔离对称性的效果。以下代码从项目根目录直接执行。

```python
from clock_orchard import ANCHORS, fit, truth, error_metrics
half = [0.05, -0.05, 0, 0, 0.05, -0.05, 0, 0.05, -0.05, 0] * 2
offsets = half + half[::-1]
points = [(a, truth(a) + d) for a, d in zip(ANCHORS, offsets)]
for method in ("ols", "ts"):
    print(method, error_metrics(fit(points, method)))
```

在同一批留出查询上，OLS 的 MAE 为 3.18×10⁻¹¹ ms，TS 为 4.37×10⁻¹² ms。两者都恢复约 40 ppm 的正确频偏。它揭示多数观测被改动这一比例本身不足以确定误差；扰动方向和沿时间轴的安排也会影响结果。本例具有特意构造的对称性，不能据此推断任意双向误差都可抵消。

**关闭目标**：在局限或回归测试中保留一次符号平衡的成对扰动检验，给出明确的构造与查询误差，并保留原来的单向延迟结论。
