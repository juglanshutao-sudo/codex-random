# P01 独立评审 · 来源、事前承诺与测量

评审人 `/root/review_sources`。对象为 Git `da0ce4eb03909394051b41ba00da8d19fb136414` 的 V1。其父提交 `1c945ecfc159f3999ae33d23da0aeb3abad13467` 已有提案与四时段 V0。版本顺序支持事前提出检验方向。仅凭仓库历史无法确认开发者何时首次查看每项结果。

## 主要意见

1. **V1 缺少已承诺的观测数据检验。** `evidence/01-research.md` 第 27–29 行选定了 NAB 的出租车乘客数、六周时间范围、前四周校准和后两周留出，并承诺提供导入方法。`git ls-tree -r --name-only da0ce4e -- .` 列出十二项文件，只有合成结果及示例。缺少这项交付使读者无法独立检验真实过程中同一估计的表现。建议补充校验源 blob 的导入器、掩蔽配置、样本分母、两个方法的误差与残差，并保留乘客数这一适用范围。[原提案](../evidence/01-research.md) · [NAB 数据说明](https://github.com/numenta/NAB/blob/master/data/README.md)
2. **合成假设获得有条件支持。** 提案第 19–25 行规定稳定日型、至少三日直接观测、与均分比较留出 MAE 和逐段零残差。V1 在 12 个种子上均执行这项比较，公开了两个失效场景。三个场景都用同样的长期完整历史与随机缺读；实验没有估计“峰值时更容易缺读”造成的偏差。具体种子、噪声方差、遮挡分布和 14/7 日长度首次见于 V1。建议将可验证的事前方向与这些实现取值分别标明，按相同遮挡日历在两个方法间配对。[合成试验](../experiment.py)
3. **已有方法和新贡献有明确边界。** GitHub 内容接口返回的三个 blob 与提案逐一相符。demandlib 已对标准负荷形状按总量缩放，pandas 在线性分支调用 `np.interp`，SciPy PCHIP 保持单调并讨论斜率的加权调和平均。另有更接近的时序比例分摊前例，IMF 第六章按期内指标比例分配已知总量。该项目的可辨认贡献是把同一表具的历史单小时增量、每缺口整数守恒、容量与逐小时锐界一起输出。建议在方法说明承认比例分摊前例并将新意落到可审计的组合。[demandlib 源码](https://github.com/henhuy/demandlib/blob/dev/demandlib/bdew/elec_slp.py) · [pandas 源码](https://github.com/pandas-dev/pandas/blob/main/pandas/core/missing.py) · [SciPy 源码](https://github.com/scipy/scipy/blob/main/scipy/interpolate/_cubic.py) · [IMF §6](https://www.elibrary.imf.org/view/book/9781475589870/ch006.xml)

## 实际复核

以下命令从项目目录执行。单测报告 `Ran 7 tests ... OK`，示例与合成两组 `cmp` 均退出 0。

```sh
python -B -m unittest -v
python -B evidence/v0_probe.py
python -B experiment.py > /tmp/18dc73-source-review-p01.json
cmp /tmp/18dc73-source-review-p01.json evidence/synthetic.json
python -B ledger.py data/anchors.csv --training data/training.csv --max-per-hour 90 > /tmp/18dc73-source-review-p01.csv
cmp /tmp/18dc73-source-review-p01.csv evidence/example.csv
sha256sum evidence/synthetic.json evidence/example.csv
```

| 场景 | 均分 MAE | 日型 MAE | 日型胜出 / 种子 | 隐藏小时数（跨种子） | 最大守恒残差 |
|---|---:|---:|---:|---:|---:|
| 稳定 | 12.70801 | 2.33178 | 12/12 | 1935 | 0 |
| 平移六小时 | 12.19845 | 22.94057 | 0/12 | 1935 | 0 |
| 转平 | 2.20879 | 14.29974 | 0/12 | 1935 | 0 |

合成 JSON 的 SHA-256 为 `6e814c48e6e53a19b2fcef2dc016ebf728cc7f889e012e10d2738e543c5f8c0a`，示例 CSV 为 `4175ccc5990509a500a851ba46389f0b1dc0c142bf4ce07cf82920dea32ca1bc`。

**评审者独立计算的观测对照。** 对 GitHub 返回的源文件 blob `f44fb7f69e088df2a836b840aebcbde89a883ffe`，取本地日期 `[2014-07-01, 2014-08-12)`，检查连续半小时、两两相加，将首时刻按 UTC−04:00 转 UTC。共 2016 个半小时，672 小时校准，336 小时留出。以 `experiment.counter` 生成历史、对每个 `j=0..11` 执行 `trial(hist, held_out, 1000+j, None)` 再调用 `report`，得到均分 **7856.53536**、日型 **3838.62484** 乘客/小时，12/12 胜出。无容量与沿用合成遮挡种子是本次复核约定，同一条真实轨迹经 12 次遮挡不构成 12 个独立样本。该结果可用于比对后续导入器。[NAB 原始 CSV](https://github.com/numenta/NAB/blob/master/data/realKnownCause/nyc_taxi.csv)
