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
