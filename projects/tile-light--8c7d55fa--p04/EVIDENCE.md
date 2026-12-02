# 一格光量 · 验证记录

本记录对应可评审版 0.3.0、数据版本 1。作者为批次 20261201-8c7d55fa 的 P04 负责人。独立审查与作者复测分开记录。

| 阶段 | 目标与实际变化 | 运行证据 | 尚待检验 |
| --- | --- | --- | --- |
| V0 | 先写八个解析测试，然后实现传递函数、D65 Lab、面积加权分块和逐像素穷举基准。 | 实现前测试因缺少计算核而失败，实现后八项均通过。已覆盖半黑半白、颜色端点、剩余边块、色卡等距、随机小图逐候选及相位边。 | 单个已知真值无法量化在有色输入中的指标分歧。 |
| V1 | 运行完整交叉设计并加上成对消融。保存三张确定性结构图、三组种子、全部边缘相位的逐条件结果和原始输入校验和。 | 62 组源图及格宽，868 行主数据，186 次有限色卡下界比较。全线性结果与直接穷举最大绝对误差 2.22×10⁻¹⁶。96 行分层配对统计。 | 单点 ΔE76 无法回答观察尺度的影响。 |
| V2 | 独立审查与发现修正。 | 提交作者验证材料时此阶段待开展。 | 三项独立审查与必要的修正复验。 |
| V3 深化 | 在主表生成后加入观察尺度实验。先写能量守恒、循环位移、模糊尺度反转测试，再加入归一化的离散高斯卷积、数据输出和综合图。 | 新增 120 行实验结果，两项新测试通过。单像素黑白棋盘的排序在已采样的 σ=0.35 与 0.50 之间改变。最终 1800×1185 图像打开检查，三个样图等宽、下方两图含图例及单位。 | 从该简化滤波推断真实人眼的分辨阈值需要标定观看条件和观察者数据。 |

## 作者实际复测

Python 3.12.14，Linux x86_64，NumPy 2.3.5，Matplotlib 3.10.8。数据只依赖 NumPy。该环境中从空目录重生四个数值文件约 1.43 秒，逐字节比较均相同。图表的字体或 PNG 编码可能随 Matplotlib、字体库和操作系统而变化。

```sh
python -B -m unittest -v
python -B run_study.py --out reproduced
diff reproduced/conditions.csv evidence/conditions.csv
diff reproduced/paired.csv evidence/paired.csv
diff reproduced/scale_probe.csv evidence/scale_probe.csv
diff reproduced/inputs.json evidence/inputs.json
```

测试实际通过十项，完整运行的末行如下。

```text
868 rows; 186 finite-palette conditions; maximum optimum gap 2.22e-16
```

| 文件 | 作者环境 SHA-256 |
| --- | --- |
| preregistration.md | 49c0293cec3b73562a245f04e73e504a331d5a04f8167b0450a820be41af8126 |
| evidence/conditions.csv | cfb649e642bdbaf779ec2c38be482e0f38738ca8e9ee5817e77311be4f34c690 |
| evidence/paired.csv | 047094953378f6947c4cd1680ecd6ec26f4077ecfc6401105300f6788cb3286d |
| evidence/scale_probe.csv | 04748ab449090c809ae5f37a061f14d763ffa0c7529ff9f81c3292f83e9ac643 |
| evidence/inputs.json | ec7d78699d071a445c8c7dcb19ae9c15b86b56de863b5c6be4631b1a9b76c1d1 |
| evidence/tile-light.png | e430c989a64eefb097a6b97aa9465a5f234c4cadff0c32ac9937b17d20e5da99 |
