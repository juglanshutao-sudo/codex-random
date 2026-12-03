# V1 方法独立审查 · 收缩矩阵的两把尺

对象为批次 20261202-39ef7443 的 P04，源码基线 `411453a5ce37f385124c8db0397bcd473cbce85f`。评审人为独立方法审查代理 `/root/method_review`。2026-12-02 UTC。审阅了 V0 方案、README、完整三个运行模块、控制实验、测试和 raw.npz 样本。

**评定**　核心损失和配对曲线经独立计算可复现。正式输出可解释；命令行归档重汇总会因元数据字段顺序产生静默错标，需要修复。

1. **归档汇总按名称取列。** `study.summarize` 通过 `list(cell.values())` 决定三个 CSV 的 META 列值，表头则按常量 META 写入。创建 Gaussian/spike、p=16、n=21 的一格，使用标准 JSON 工具重新排键后，`summarize` 将 spectrum 写成 21、n 写成 0.75、requested_ratio 写成 spike。键顺序改变对 JSON 语义没有影响。请按 `[cell[k] for k in META]` 取值，测试重排 keys 后三份 CSV 完全等价。原始官方元数据采用生产者顺序，所审查的正式表没有错标。
2. **说明折内维度边界。** 主展示格 p=16、n=21 的四折之一留出 6 行，训练集中只有 15 行。档案 100 个重复中，折内 α=0 汇总分数全为无穷，全样本 α=0 分数却全为有限。CV 选择的 α 范围为 .30–.80。应说明调参可选择的范围也依赖折内样本量；本对照无法单独归因于这个边界。
3. **网格灵敏度核验。** 保持相同 100 个 Gaussian/spike、p=16、n=21 矩阵，把仅用于核验的真值网格细化为步长 .001，平均最优 α 分别为 .18314、.50928；相差至少 .10 的比例为 83/100，原来的 .05 主网格给 86/100。主结论方向在这项对照下保留。另查看 13 个球形 t₆ 损失选择不一致的样本，训练尺度 tr(S)/p 从 1.6473 到 2.6127，满收缩与最佳网格预测分数的差为 0.000129–0.08569 nat/维。少数重尾反例在相同训练集上可复现。

**独立数值复算。** 对主展示格第 0 和第 99 次，另以全矩阵 Frobenius 范数、slogdet 和 solve(A,Σ) 的迹计算五种方法全部分数，和 raw.npz 的最大绝对差分别为 1.28×10⁻¹⁵（Frobenius）与 7.33×10⁻¹⁵（预测）。`python -m unittest -q` 实际 6 项通过。

**复现归档重排**（在新的临时目录中生成单格）。

```python
import csv,json,tempfile
from pathlib import Path
from study import do_run,summarize
with tempfile.TemporaryDirectory() as name:
    d=Path(name)
    do_run(d,[("gaussian","spike",16,21,.75)],2,394404)
    def first():
        with (d/"conditions.csv").open() as f:
            return next(csv.DictReader(f))
    print(first()["spectrum"])
    m=d/"manifest.json"
    m.write_text(json.dumps(json.loads(m.read_text()),sort_keys=True))
    summarize(d)
    print(first()["spectrum"])
```
