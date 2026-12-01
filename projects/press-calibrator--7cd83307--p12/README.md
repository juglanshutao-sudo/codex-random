# Tint Apprentice · 黑墨校样

输入每张测量表上的黑墨网点百分比和实测 CIELAB L*，得到下一张校样的黑版设置表。可用于一个纸种、墨水、测量几何和打印设置下的 K-only 灰阶。表中 K 是施加到设备的绝对黑墨百分比。回测时记录真正施加的 K 和实测 L*。

## 从实测到校样

Python 3.9+，只用标准库。从本目录运行以下命令。最后一个命令把新校样加入训练，并保留第一版模型。

```sh
python3 -B tint.py fit data/train.csv /tmp/tint-model.json
python3 -B tint.py inverse /tmp/tint-model.json 95 80 65 50 35 20 10 > /tmp/correction.csv
python3 -B tint.py predict /tmp/tint-model.json 0 25 50 75 100
python3 -B tint.py evaluate /tmp/tint-model.json data/holdout.csv
python3 -B tint.py refit /tmp/tint-model.json data/feedback.csv /tmp/tint-updated.json
```

CSV 用 UTF-8，表头为 `group,patch,k,lstar`。每张独立印张使用一个稳定的 group；同张不同位置用不同 patch。相同 K 可以有多个独立测点。K 和 L* 都在 0–100 之间。训练需要至少两组，每一轮留下的训练数据要涵盖验证组的 K 范围。保留共同的纸白和实地锚点即可覆盖完整范围。独立评估和增量校样要求新的组 ID，避免同一张印张进入两侧。用户需确保不同 ID 确实来自独立印张。

目标 50 在示例中对应 K=48.11%。导出的 `k_low,k_high` 给出数学解区间，`k_mid` 是区间中点。平台会产生多个等效设置；区间不能当成测量误差的置信界。目标超出纸白或实地的实测亮度时标记 `unreachable` 并留空。软件在测量范围外拒绝预测。根据设备精度量化 K，打印和测量后再决定是否采用修正。

## 训练、检验、修正

按印张均衡权重，在相同 K 上合并观测，以 pool-adjacent-violators 求非增的加权最小二乘拟合。在两个端点间逐次加入垂直误差最大的节点，比较 2、3、5、9 个节点上限和完整拟合。每次留出整组，按每组 MAE 的平均值选取模型，平手优先简单者，再用全部训练组重拟合。JSON 保存观测、曲线、基线、全部验证折和选择结果。独立测试用另存的组，只在评估阶段读入。基线是同一投影的两端连线。反馈模型追加新组后重新选参，旧组与新组等权。

运行完整流程或测试，示例输出可与 `evidence/demo/` 逐文件比较。

```sh
sh examples/proof.sh /tmp/tint-proof
python3 -B -m unittest discover -s tests -v
```

| 独立检查 | 训练数据 | 验证数据 | 学习曲线 MAE / L* | 端点线 MAE / L* |
|---|---:|---:|---:|---:|
| 相同工况的模拟校样 | 6 张 | 3 张 | 1.014 | 5.165 |
| 模拟换纸，反馈前 | 6 张原纸 | 3 张新纸 | 2.782 | 2.189 |
| 模拟换纸，反馈后 | 原纸 6 + 新纸 2 张 | 同上 3 张 | 2.263 | 2.083 |
| 公开 Fogra 跨工况 | 4 个工况 | FOGRA39L | 3.214 | 3.341 |

模拟器使用固定的种子、每张不同的纸白/实地/中间调偏移和逐点噪声。更换工况后反馈改善了模型，端点直线在这些新纸上仍有较低的平均误差。FOGRA39L 的 28 个真实黑通道观测在拟合和选参时全部留出；最坏误差达 9.364 L*。Fogra 数据代表不同参考印刷条件，缺少同机跨印张的实测重复性。没有用实体打印机验证本项目给出的设置。[实验协议](history/protocol.md) · [原始组和生成器](data/) · [迭代记录](history/versions.md)

## 工作流和参考实现

* ArgyllCMS 的 printcal 支持从色阶测量建立线性化、用新测量重校、对先前结果验证。此处的直接需求证据是该工具记录的测量和重校工作流；小型印刷工作室需要可审计的 CSV 和按印张留出评估，是本项目的设计推断。Argyll 还支持多通道和原生 .cal 文件。本工具输出供人工打样的单黑版设置表。[ArgyllCMS printcal](https://www.argyllcms.com/doc/printcal.html)
* scikit-learn 说明加权单调最小二乘的约束和点间插值。本实现固定黑墨增加时亮度非增，额外处理平段逆解和外推边界；节点删减产生压缩近似。[Isotonic regression](https://scikit-learn.org/stable/modules/isotonic.html)
* LeaveOneGroupOut 一次保留一整组，本工具据此按印张选节点预算，再用独立文件测试。通过组内平均和组间平均给每张校样同等影响，模型选择仍受组数限制。[LeaveOneGroupOut](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.LeaveOneGroupOut.html)
* ICC 登记的 FOGRA39L 包含 1617 个色块，纸白衬底、涂布纸胶印。本项目从 Debian icc-profiles-free 的五个 Fogra CTI3 文件提取 C=M=Y=0 行的 SAMPLE_ID、CMYK_K、LAB_L，共137行。派生 CSV 已改列名并按工况分配训练/测试。Fogra 是原始数据提供者，打包文件的著作权及许可见随附原文。本项目的 L* 指标与密度计 TVI 计量不同。[ICC FOGRA39 登记](https://registry.color.org/cmyk-registry/fogra39) · [来源、仪器和 SHA-256](data/fogra-sources.json) · [原许可](data/Fogra-LICENSE)

`python3 -B data/prepare.py` 重建模拟数据；系统安装 Debian icc-profiles-free 后加 `--icc-dir /usr/share/color/icc` 可重新提取五组实际数据。正常运行直接读取已附的 CSV。
