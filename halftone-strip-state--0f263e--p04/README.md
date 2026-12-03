# 分条印刷的误差记忆

打印机每处理完一条带，只需保存多少信息，下一条带才能接着印？这里用同一张线性灰度图比较整图蛇形扫描、保存误差行后继续、以及每条带从零误差开始三种做法。每个句点都是实际二值像素。左上图的箭头标出整图中对应的位置，右上图标出真正重置的位置。

![实测点阵及两种接缝读数](evidence/study/plate.png)

**主假设被拒绝。** 分带高度 16 时，从零开始使 16 对样本的接缝带模糊误差中位数相对增加 76.41%，超过事先设定的 25%。但最坏的整图有符号均值偏差绝对值达到 1.335 个百分点，超过“低于 1 个百分点”的门槛。两项条件必须同时成立。精确传递误差行的 80 个分带组合全部逐像素复现整图。[原始汇总](evidence/study/summary.json)

## 自己跑一次

需要 Python 3.10+。在本目录安装依赖并运行。`study` 会在指定目录生成完整的实验结果。`compare` 对用户的同一张图执行两种分带策略，写出点阵、整图偏差及逐缝数据。使用新的输出目录可保留先前结果。

```bash
python -m pip install -r requirements.txt
python strip_lab.py study --out my-study
python strip_lab.py compare evidence/study/images/ramp-source.png --height 31 --phase 7 --out my-ramp
python -m unittest -v test_raster
```

`part` 支持跨进程中断与恢复。`--until` 为下一条尚未处理的行（从 0 起算）。以下两条命令从同一幅图分别打印前 31 行和剩余 113 行。把两张图按顺序竖向拼接，即可与 `evidence/study/images/edge-full.png` 比对。执行时请输入不同的输出文件名。`part` 可处理单行，也可一次处理整图。`compare` 需要至少 17 列，并且至少一个内部接缝距上下边缘各 8 行。

```bash
python strip_lab.py part evidence/study/images/edge-source.png --until 31 --state-out row31.json --out first.png
python strip_lab.py part evidence/study/images/edge-source.png --resume row31.json --out rest.png
```

输入限 Pillow `L` 模式的 8 位灰度文件，字节按线性光强解释，0 为黑，255 为白。带高度是像素行数，`--phase 7` 表示第一段有 7 行，随后每段使用指定高度。奇数行从右向左扫描。断点以小端二进制 64 位数保存每列一个误差值，另存绝对行号、尺寸、算法标识、源像素摘要与完整性校验和。源图任一像素改变都会拒绝恢复。此实现解码整张源图，便于断点绑定与任意区间校验，单次扩散只使用两条误差行。 [已验证断点](evidence/checkpoint/verification.json)

## 读数与反例

主试验用八个固定互补色阶及两个分带相位。表内是同一窗口在连续扫描与重置时的滤波 RMSE，单位为满量程的百分点。整图正偏差表示打印结果更亮。次要实验另覆盖高度 8、31、64，以及横向线性渐变和斜边。

| 输入、带相位 | 连续扫描 | 重置 | 重置整图偏差 |
|---|---:|---:|---:|
| 色阶 24，相位 7 | 0.483 | 2.881 | −1.335 |
| 色阶 42，相位 0 | 0.755 | 1.394 | −0.885 |
| 色阶 69，相位 0 | 0.985 | 0.945 | −0.301 |
| 横向渐变，相位 0 | 0.685 | 0.954 | 0.000 |
| 斜边，相位 0 | 0.873 | 1.282 | −0.141 |

色阶 69（及互补色阶 186）在相位 0 的接缝带 RMSE 略微降低。渐变的整体偏差近零也能伴随接缝带误差增加。样本是确定性构造，互补色阶具有对称性。这些数据描述给定网格，不能估计真实图像的发生率。滤波会把接缝之后的误差扩散到接缝之前，剖面上的负偏移也会有响应。无打印设备、纸张点增益和观察者实验。[逐格结果](evidence/study/measurements.csv) · [逐缝剖面](evidence/study/profiles.csv)

## 重算与证据

- [事前冻结的协议](docs/preregistered.txt) 规定了色阶、相位、裁切、滤波和联合拒绝条件。[实验设计](docs/design.md) 解释误差模型、数据字段、参照及差异。
- [全部输入与二值输出](evidence/study/rasters.npz) 中 `src_*` 是 8 位灰度，`full_*` 是整图基线。`目标_高度_相位_策略` 是按行压位的数据，用 `np.unpackbits(bits,axis=1,count=160)` 还原。PNG 另含三组可单独观察的样本。
- [V0 精确有理数试验](evidence/v0/output.txt) · [跨进程恢复样张](evidence/checkpoint/) · [V1 单元试验](evidence/tests-v1.txt) · [阶段记录](docs/iterations.md) · [审查入口](reviews/README.md)。

**两种整图偏差。** 主假设检查“重置点阵减原图”的绝对偏差。色阶 24、相位 7 时，连续扫描本身偏暗 0.223397 个百分点，重置结果偏暗 1.334508 个百分点，相减得到重置新增的 −1.111111 个百分点。16 对中的最大新增偏差绝对值为 1.111111 个百分点。`compare` 的 `signed_mean` 和 `signed_change_from_carry` 分别给出相对目标及相对连续扫描的差，均为 0–1 单位。[16 对的百分点读数](evidence/v2/primary-bias.csv)

`part` 和 `compare` 在写入前核对输入、断点及每个输出的路径和文件身份。指向输入或另一输出的硬链接、符号链接和重复路径都会报错。有效的多文件输出先私下写完，再逐一原子替换。提交异常时会回退已替换的目标。断电时多个文件没有单一事务保证。
