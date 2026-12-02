# Lift Pyramid · 可逆整数图像金字塔

在终端中分解灰度图，查看每一层的近似与三个方向的细节，修改系数后回到原像素坐标检查误差。适合图像编码课程中解释分辨率分层、负数取整和边界效应。只需 Python 3.9+ 标准库与支持硬链接的本地文件系统。测试环境和实测耗时见 [性能记录](evidence/timing-v1.txt)。

## 用一张照片操作

在本目录运行下列命令。把 `camera-run` 设为一个新目录，会获得可重新读取的系数、两种重建结果、单独的子带，以及包含全部有符号像素误差的报告。

```sh
python3 -B demo.py camera-run
python3 -B -m unittest discover -s tests -v
```

照片含 127 × 125 个像素。演示采用三层分解，完全保留系数时输出与原始 P5 文件逐字节相同。清零第 1 层 HH 并把第 2 层 HL 的局部坐标 (3,2) 改为 −40 后，10,413 个像素发生变化，最大绝对误差为 111，误差平方和为 801,489。演示从两个已保存的图像文件再次逐像素核对差值。查看 [实录](evidence/cli-v3.txt) 与 [照片出处](examples/SOURCES.md)。

## 用自己的样本操作

```sh
python3 lift.py encode examples/signed.json signed-pyramid.json --levels 2
python3 lift.py inspect signed-pyramid.json
python3 lift.py band signed-pyramid.json 1:LH vertical-detail.json
python3 lift.py decode signed-pyramid.json approx.json --scale 1
python3 lift.py decode signed-pyramid.json exact.json
python3 lift.py edit signed-pyramid.json modified.json --drop 1:HH --set 2:HL:0:0:-6
python3 lift.py decode modified.json modified-image.json
python3 lift.py diff examples/signed.json modified-image.json pixel-errors.json
```

输入支持非空矩形 JSON 整数矩阵，以及 P2 文本和 P5 二进制单图 PGM（maxval 1 至 65535，16 位为大端）。JSON 可表示负样本。PGM 输出沿用原 maxval，超范围会报错，此时选用 JSON 即可查看真实值。像素相等与原头部注释、文本编码无关。每个输出必须使用新路径，写完后一次公布文件；错误不会更改已有输入。批量编辑先执行所有 `--drop`，再按给定顺序执行 `--set`。行、列坐标从 0 起，层号从 1 起。

`inspect` 给出各子带的高、宽、最小值、最大值及系数平方和。单行或单列可能产生空细节带，形状会保留且能量为零。`band` 导出整数矩阵；高度为零的带导出空数组，宽度请查 `inspect`。细节带允许逐值修改或整带清零。中间 LL 通过逆变换更深的层得到。`decode --scale 0` 恢复全尺寸；`--scale 2` 还原第 2 层 LL。层数可从 0 到两轴逐次向上取半直到 1 × 1 的次数，默认取最大值。`diff` 定义残差为重建减原图，保存有符号矩阵、改变数量、最大绝对值和平方和（SSE）。5/3 双正交变换与整数取整不保持欧氏能量，丢带的系数平方和与像素残差 SSE 要分别读取。

## 数学约定与存储

原点固定在偶数相位。对一行或一列，取偶数位 E 和奇数位 O，先预测再更新。右式的除法一律向负无穷取整。

```text
D[i] = O[i] - floor((E[i] + E[i+1]) / 2)
S[i] = E[i] + floor((D[i-1] + D[i] + 2) / 4)
```

采用整样本对称延拓，端点外的相邻值绕端点镜像。对于上式，这等同于将 E、D 的越界索引钳制到各自最近的有效索引。单样本线直接保留。逆变换先从 S 减去同一更新量恢复 E，再将 E 的预测量加回 D 得到 O。由于逐步恢复相同整数，自然数长度和负值都无需特殊舍入补偿。

手算例 `[6, -1, 3, 5, -2]` 的预测值为 `[4, 0]`，所以 D 为 `[-5, 5]`。两端镜像后，更新量为 `[-2, 0, 3]`，最后的打包结果为 `[4, 3, 1 | -5, 5]`。逆向撤销两步即可逐值校验。

默认每层先行后列，逆向先列后行。子带名字的第一字母指水平滤波，第二字母指垂直滤波。打包次序如下，原矩阵大小不变。左上角可继续分解。整数取整使行列顺序影响系数，比较其他实现时必须匹配相位、边界和顺序。

```text
          ceil(w/2)    floor(w/2)
         ┌───────────┬───────────┐
ceil(h/2)│    LL     │    HL     │
         ├───────────┼───────────┤
floor(h/2)   LH      │    HH     │
         └───────────┴───────────┘
```

默认行优先沿用持久化格式 `lift-pyramid/1`，其中包含 `packed` 整数矩阵、各层 `shape` 和 `low_shape`（均为高、宽）及可选的 PGM 灰阶上限。读回时由矩阵尺寸重新推导每层形状并校验。矩阵本身可用文本编辑器修改，修改过的系数仍可合成，再通过原图计算差异。

## 对照 OpenJPEG 的分辨率图像

要从同一个输入复现 OpenJPEG 在零原点整图上的分解顺序，使用 `--axis-order columns-first`。该选项在每级先变换列再变换行。逆向、取子带与读取中间尺度都会使用已保存的顺序。原有行优先文件继续按原方式读取。列优先文件使用 `lift-pyramid/2`，显式记录 `axis_order`，旧读取器会拒绝未知版本。

```sh
python3 lift.py encode examples/camera-127x125.pgm columns.json --levels 3 --axis-order columns-first
python3 lift.py decode columns.json columns-scale2.json --scale 2
python3 -B tests/compare_orders.py
```

参考矩阵来自通过 Pillow 13.0.0 调用 OpenJPEG 2.5.4：独立生成三张整数灰度图，各编码为可逆 JP2，再以指定的分辨率解码。测试输入控制对比度以免 8 位显示钳制掩盖 LL 值。五张降分辨率矩阵共有 152 个像素，行优先与参考相差 48 处，列优先全部相等。这是指定格式、原点和尺寸上的 LL 校验，未测试带偏移的分块、熵编码或完整 JPEG 2000 兼容性。独立生成器只用于更新参照，离线测试直接读取已保存矩阵。使用装有 Pillow 与 OpenJPEG 的环境可重建参考文件：

```sh
python3 -B tests/make_openjpeg_fixture.py regenerated.json
cmp regenerated.json tests/openjpeg-ll.json
```

[按样本的实际差异](evidence/openjpeg-v3.csv) · [基准生成器](tests/make_openjpeg_fixture.py) · [OpenJPEG 实现](https://github.com/uclouvain/openjpeg/blob/v2.5.3/src/lib/openjp2/dwt.c)

## 参照、验收与边界

- JPEG 委员会介绍按分辨率读取的 JPEG 2000 核心编码系统。本项目把分辨率选择落实为可写出的每级 LL，并将系数单独存成 JSON。熵编码、码率控制、JP2 容器及渐进式网络传输在项目范围之外。[JPEG 2000 概述](https://jpeg.org/jpeg2000/)
- OpenJPEG 的 `dwt.c` 区分奇偶起点、低/高通长度与边缘样本，并有并行纵向通道。此实现固定原点为偶相位，用纯 Python 给出可读的预测与更新步骤。互验采用全网格反射的独立 V0，公开手算系数，均未声称 JPEG 2000 码流互通。[OpenJPEG v2.5.3 DWT](https://github.com/uclouvain/openjpeg/blob/v2.5.3/src/lib/openjp2/dwt.c)
- 美国国会图书馆区分整数可逆 5/3、浮点不可逆 9/7 和量化对无损性的影响。本项目保留完整整数系数作为无损对照，通过丢带和确定性单点修改测量受损程度。照片与合成样本的损失都可逐像素检查。[有损说明](https://www.loc.gov/preservation/digital/formats/fdd/fdd000140.shtml) · [无损说明](https://www.loc.gov/preservation/digital/formats/fdd/fdd000139.shtml)

`v0/probe.py` 枚举 19,530 个短向量。测试将主实现的正向系数与独立反射算法逐个核对，另测两维手算系数、1…8 的矩形各深度、退化轴、常量、角点冲激、有符号矩阵、16 位 PGM 与拒绝错误输入。Python 整数避免固定字长溢出；实际文件规模受可用内存和解释器整数/JSON 解析限制。整张矩阵驻留内存，读写 JSON 的主要用途是教学与核验。 [测试结果](evidence/tests-v3.txt) · [阶段记录](iterations.md)

项目编号 20261201-60acf055-P15，类别 G（算法与基础系统），负责人 `/root/p15`。源码与教学样例由项目作者编写，采用 MIT 许可，摄影样例单列为 CC0。开发使用 Python 标准库、Superpowers 测试驱动流程及独立参考算法。源码入口为 `lift.py`，数学内核位于 `pyramid.py`，图像文件解析位于 `imageio53.py`。
