# P02 独立评审 · 复现与反例

评审人 /root/replicate，冻结提交 `5552713b2b21e01df0a78b94917f4924b8b59a91`。依 Git 树逐文件校核 blob ID 后复制至独立快照。CPython 3.12.14、C99 系统编译器、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。以下命令在快照项目目录运行，目录名代表独立输出。

```sh
python experiment.py run --out full
python analyze.py full --out report
python experiment.py run --out alternative --sizes 24 --temperatures tc --seed 39391
python analyze.py alternative --out alternative-report
```

正式网格含 128 条链。比较新旧 blocks.npz 后，128 个数组的 3,670,016 个整数逐一相等。用独立脚本取 L=24、Tc 的逐块一二阶矩，在每链用 32 批 ×128 块独立计算批均值样本方差与单转移边际方差，换算几何平均的每 ESS 邻边成本为 Metro 133370.0516 与 Wolff 5428.1187，效率比 24.57021638。独立主种子 39391 的主格效率比 24.86025，近似 95% 区间 19.77805–31.24838。核心结论在声明的温度、大小、观测量、计费定义和批宽下获得支持。

**阻断问题：小晶格校准漏报。** 以下合法短链的 Wolff |m| 在 Tc 和 4.5 的枚举偏差分别为 +11.95872962 和 −10.15833996 个跨链标准误。两项均在 cost.csv 标为 False，但 analyze.py 退出 0，生成的 report.md 写“之外有 0 项”。分析用 `is False` 比较 NumPy 布尔量，未触发失败。因此用户看报告会接纳本该拒绝的校准。

```sh
python experiment.py run --out rejected --sizes 4 --temperatures tc 4.5 --seeds 2 --warm 8 --blocks 1024 --seed 3
python analyze.py rejected --out rejected-report
```

**短数据边界。** 运行 `experiment.py run --out shortest --sizes 8 --temperatures tc --seeds 4 --warm 128 --blocks 512 --seed 910` 再分析。退出 0，但半链仅含一个 256 块批次，`var(ddof=1)` 发出自由度警告，ratios.csv 两个观测量在 first_half/256 上均写入三个 nan。此格的样本方差和区间不可估。

验收应让上述 seed 3 的报告给出两项失败并以非零状态退出，同时默认正式网格仍通过。512 块运行应明确标记半链/256 的批数和不可估原因，或跳过该敏感性项并在报告说明，保留全链主结果。
