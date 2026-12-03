# 分条印刷的误差记忆

打印机每处理完一条带，只需保存多少信息，下一条带才能接着印？这里用同一张线性灰度图比较整图蛇形扫描、保存误差行后继续、以及每条带从零误差开始三种做法。图版上每个黑白方格对应一个二值像素。左上图的箭头标出整图中对应的位置，右上图标出真正重置的位置。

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

输入限 Pillow `L` 模式的 8 位灰度文件，字节按线性光强解释，0 为黑，255 为白。带高度是像素行数，`--phase 7` 表示第一段有 7 行，随后每段使用指定高度。奇数行从右向左扫描。断点以小端二进制 64 位数保存每列一个误差值，另存绝对行号、尺寸、算法标识、源像素摘要与完整性校验和。源图任一像素改变都会拒绝恢复。`part` 解码整张源图，便于断点绑定与任意区间校验，单次扩散只使用两条误差行。 [已验证断点](evidence/checkpoint/verification.json)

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

## 超长图的逐块打印

`stream` 从磁盘按行块读一张单帧、8 位二进制 P5 图，向磁盘写 P4 单色条带。`--block-rows` 控制一次进入扩散器的行数（1–1024）。同一图像尺寸和源像素可交换 `part` 与 `stream` 的检查点，磁盘图像的容器可不同。运行期间源文件需保持稳定。每次启动先以 64 KiB 缓冲扫描完整源像素以校验身份，然后定位断点读取需要的行；越多次恢复，就越多次通读源文件。像素块和状态所需内存随宽度及块高增长，独立于图像总高度。

```bash
python -c "from PIL import Image; Image.open('evidence/study/images/edge-source.png').save('edge.pgm')"
python strip_lab.py stream edge.pgm --block-rows 5 --until 31 --state-out pgm31.json --out first.pbm
python strip_lab.py stream edge.pgm --block-rows 3 --resume pgm31.json --out rest.pbm
python stream_benchmark.py --out tall-run.json
```

基准在 383 × 12,001 的合成灰度图上用独立进程分别运行整图和四条带。断点位于第 1,714、6,001 和 11,999 行，四个进程分别以 1、17、31 和 2 行为块。576,048 个拼接后的 PBM 栅格字节与连续输出全部相同，包含每行的填充位。另有一个 300 行对照进程；实测峰值 RSS 连同 Python 解释器、库、短/全图任务和各条带一起列在记录中。RSS 随操作系统和进程环境浮动。P5 通用规范使用指定的传递函数；本试验用其线性样本变体，直接解释绘图测试卡的灰度数值。 [运行记录](evidence/v3/stream-benchmark.json) · [PGM](https://netpbm.sourceforge.net/doc/pgm.html) · [PBM](https://netpbm.sourceforge.net/doc/pbm.html)

## 斜边应与哪个目标比较

固定同一张斜边图、16 行条带、相位 0。在每一条合格接缝后取四行，分别用两种参照计算满量程 RMSE（百分点）。`对称滤波` 将输出及目标均用 σ=2 的同一高斯滤波。`锐利目标` 将滤波输出直接与原始斜边比较。离边距离沿边界的法线测量。近区和远区不含中间 3–8 像素的过渡带，全区包含过渡带。

| 范围 | 像素 | 对称滤波，连续 / 重置 | 锐利目标，连续 / 重置 |
|---|---:|---:|---:|
| 接缝带全区 | 4,608 | 0.873 / 1.282 | 3.698 / 3.718 |
| 离边 ≤3 像素 | 208 | 1.279 / 1.730 | 16.889 / 16.561 |
| 离边 >8 像素 | 4,048 | 0.853 / 1.190 | 0.853 / 1.190 |

在近区，锐利目标下的 RMSE 因重置略降，对称滤波下则上升。锐利目标误差等于点阵残差加上目标自身的模糊误差，两项可能部分抵消。重算表覆盖原有八组高度与相位、两种策略和三个区域，并保存交叉项与目标自身的模糊误差。它是后续诊断；主假设继续按原来的窗和参照判定。[48 项读数](evidence/v3/edge-reference.csv)

```bash
python edge_reference.py evidence/study/rasters.npz edge-reference.csv
python -m unittest -v test_raster test_outputs test_stream
```

[独立终验与受审提交](reviews/accepted.md)
