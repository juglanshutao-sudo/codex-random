# 阶段记录

## V0 · 恒等式探针

目标是用最小输入检验预设抵消量是否精确为 0.18。用标准库 Fraction 将每层事件残差单独保留，在 200 个相同分母的预报上计算细层绝对值和合箱绝对值。

```bash
python -B evidence/v0/probe.py
sha256sum -c evidence/v0/SHA256SUMS
```

[原始输出](evidence/v0/run.txt)记录 +18、−18、粗箱 0、细层与抵消量 9/50。[V0 摘要](evidence/v0/SHA256SUMS)绑定输入、计算和输出。此时尚无多种分箱、噪声模拟及导出。

## V1 · 可运行的完整研究工具

从 V0 的两行演示扩展到精确分层聚合、三种分箱、证书、原始分数、固定种子的校准零假设分布与 SVG 导出。加入非嵌套反例，计算三组样本量的理论均值并留存 1200 条模拟观测。README 的核心命令可在新目录重跑。额外的证据生成命令为：

```bash
python -B run.py examples/nonnested.csv --width 1/2 --out reports/two
python -B run.py examples/nonnested.csv --width 1/3 --out reports/three
inkscape reports/coarse/reliability.svg --export-filename=reports/coarse-plate.png
sha256sum -c evidence/v1/SHA256SUMS
```

[验证日志](evidence/v1/verification.txt)记录 8 项用例，通过正常 CLI 导出后重新读取 JSON、SVG 和模拟 CSV，还验证无效输入不会留下报告目录。两套非嵌套分箱的原始读数分别见[二等分](evidence/v1/two/summary.json)和[三等分](evidence/v1/three/summary.json)。Inkscape 重新打开实际 SVG 并渲染了 [800×520 图版](evidence/v1/coarse-plate.png)，作者检查坐标、点位、图例和摘要均可按原始数值辨读。无头 Chromium 受运行环境的 crashpad socket 限制，图版核查使用 Inkscape。代码与实验结果绑定于 [V1 摘要](evidence/v1/SHA256SUMS)。V1 冻结时未进行独立评审；关联样本与大批量模拟的性能仍在本次验证范围之外。

## V2 · 通用图题与逐箱计数

两份 V1 评审发现：导入完全校准的三层预报后，原图仍断言一个箱掩盖了两个误差。以 8 条预报、3 个概率层复现，[修改前回归记录](evidence/v2/before.txt)保留了旧标题。修订后图题为 “Reliability by forecast probability”，按精确证书中抵消量大于零的箱数显示图尾，并加大空心圆以区分同位的菱形。采用 V1 原始算式和箱边重新导出三组数据。

| 实测输入 | 抵消箱／非空箱 | 总抵消 | 800×520 实际渲染 |
| --- | ---: | ---: | --- |
| 完美校准的三层 | 0/1 | 0 | [零抵消](evidence/v2/zero.png) |
| 经典双层 | 1/1 | 9/50 | [一箱抵消](evidence/v2/one.png) |
| 四个概率、两箱均有双向偏差 | 2/2 | 1/5 | [两箱抵消](evidence/v2/several.png) |

```bash
python -B run.py examples/calibrated.csv --edges 0,1 --out reports/zero
python -B run.py examples/multiple-cancellations.csv --edges 0,1/2,1 --out reports/several
inkscape reports/zero/reliability.svg --export-filename=reports/zero.png
python -B verify.py
python -B reviews/method-probe.py
python -B reviews/literature-probe.py .
```

作者逐张打开渲染结果，三图图题、图例、抵消箱数与证书一致，零抵消图中央能同时看到圆和菱形。[9 项回归](evidence/v2/verification.txt)、[方法探针](evidence/v2/method-probe.txt)、[文献探针](evidence/v2/literature-probe.txt)均完成。此阶段的等频策略仍会产生 99/1 分割。[V2 文件摘要](evidence/v2/SHA256SUMS)对应该阶段快照。历史 V1、V2 的源码摘要应在相应冻结版本核验。
