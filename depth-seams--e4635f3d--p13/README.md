# 雾中插景 · Depth Seams

给已有雾层插一块实心灯牌。合成人员可以移动同一批像素的深度，观察雾如何覆盖文字，再查出某个像素的亮度由哪几段介质和哪块表面贡献。本项目是批次 20261202-e4635f3d 的 G 类 P13。采用可独立运行的 Python CLI、版本化逐像素深图和原创 224 × 128 站台场景。

![灯牌在雾前、两层雾中及雾后时的实测图与单条光线](evidence/depth-audition.png)

三个圆圈标记同一笔橙色字。灯牌在深度 1、6、13 时，到达牌面的透射率依次为 1.000、0.696、0.419。前景栅栏作为独立的 holdout，只留下栅栏前面的少量雾。图中深色格纹表示透明部分。

## 直接使用

从本目录执行。实测 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0；依赖可用 `python -m pip install -r requirements.txt` 安装。CLI 的路径参数支持空格，普通 JSON 与后缀为 `.gz` 的 gzip JSON 都可读取。下面是 POSIX shell 命令。

```sh
python depth_seams.py trace examples/one-ray.deep.json 0 0
python depth_seams.py trace examples/inserted/merged.deep.json.gz 64 47 --json

p=examples/station
python depth_seams.py compose "$p/plate.deep.json.gz" "$p/mist.deep.json.gz" \
  "$p/plume.deep.json.gz" "$p/sign.deep.json.gz" --holdout "$p/fence.deep.json.gz" \
  --at 64 47 -o work/middle
python depth_seams.py compose work/middle/merged.deep.json.gz \
  --move exit 7 --at 64 47 -o work/deep
```

打开 `work/middle/flat.png` 和 `work/deep/flat.png` 对照文字。每次使用一个新的输出目录。拼错源名、不同的尺寸、非法 alpha、越界像素或重用目录会给出错误。改正后可重用失败时尚未创建的目录。也可用 `python depth_seams.py demo -o work/sources` 新建原始的五个图层。把栅栏改为普通输入即可看见栅栏自己的材质。命令 `--move ID DZ` 对所有输入里该 ID 的深度增加 DZ，同一次调用支持多项。保留源文件可更改或撤回 holdout，已切除的数据不会出现在导出深图中。

## 交接文件

| 文件 | 约定 |
| --- | --- |
| `merged.deep.json.gz` | 已切好深度区间，可再次插入、移动或平面化。普通不透明面后的样本保留。 |
| `linear.npy` | NumPy float64，形状 (高, 宽, 4)，线性 Rec.709 预乘 RGBA，可保留大于 1 的 RGB。 |
| `flat.png` | 8 位显示图，将 RGB 解预乘、裁到 [0,1]、转 sRGB 并保留线性 alpha。 |
| `trace.json` | 指定 `--at X Y` 时输出。按顺序记录命中的源、局部分量、进入和离开透射率、有效预乘贡献与累计结果，以及该次合成实际使用的裁切深度。 |

坐标从左上 (0,0) 开始。JSON 的 `width`、`height` 是正整数，`rows[y]` 是扫描线的连续段序列，每段为 `[数量, 样本列表]`，整行数量之和必须等于宽度。一个无样本像素可写 `[1, []]`。每个深图使用同一像素网格、深度单位与递增的远向轴。原始输入实例见 [单像素深图](examples/one-ray.deep.json)。

- 面使用 `kind=surface`、`id`、`z`、`rgba` 和可选整数 `order`（默认 0）。同深度先按 order 再按 id 的 Unicode 次序，重复同一排序键报错。端点处的面位于刚结束的体段之后、刚开始的体段之前。
- 均匀体使用 `kind=volume`、`id`、`z`、`back`、`rgba`。要求有限厚度大于 0，单通道 alpha 在 [0,1) 内。RGBA 的 RGB 已预乘，允许 HDR；当 alpha 为零时 RGB 也必须为零。无法从完全不透明的体 alpha 还原有限消光系数。
- 输出体段带 `media` 数组，每项是 `{id, tau, color}`。tau 为此段内积分光学厚度，color 是线性未预乘源色。重开时沿用这些贡献项，因此可独立移动重叠过的介质。输入也可直接使用这一形式。
- 对于 `--holdout`，每个像素使用遮罩图层中最近的全不透明面。裁掉同深度及更远的彩色面，截短跨过这一深度的体积。遮罩本身不写入输出，可重复指定多份遮罩。普通输入里的面按自身 RGBA 合成。

## 数值与验证

从原体 alpha 求光学厚度 `tau = -log1p(-alpha)`，每个子段按长度比分配 tau。共占一段的介质以各自 tau 为权重混合源色，子段 alpha 用 `-expm1(-sum(tau))` 求出。前向按进入透射率 T 乘以局部预乘颜色累加，离开体段的透射率为 `T * exp(-sum(tau))`。面贡献同样乘 T，经过面后乘 (1−alpha)。直接累计 alpha 可保留极薄体样本。算法为逐像素有限精度实现，输入扫描线在内存中展开；以小型合成片段为目标，无实测长片吞吐量。

```sh
python -B v0_probe.py
OPENBLAS_NUM_THREADS=1 python -B verify.py
python -B make_plate.py
```

[V0 实测](evidence/v0.json) 中，长度为 2、alpha=.75 的蓝雾正中插入红面，前段透射率为 .5，最终预乘 RGBA=(.5,0,.5,1)。[完整原始结果](evidence/verification.json) 覆盖重叠有色体、端点、近透明 alpha=1e-18、共深面排序、输入的全部 24 种排列、文件重开后二次插层及单独移雾。复验独立基准从原始体采样，不调用分割器，精确处理面深度，按均匀小格中点累积消光及发射。对于记录中的一条 HDR 光线，400、4,000、40,000 格的四通道最大偏差分别为 8.29e−5、3.60e−5、3.91e−6。重开后插层与从原图直接合成的差为 1.11e−16，两张显示图相同。结果仅覆盖随附案例。示例中的两个雾层及站台图像均由 `demo.py` 生成。

## 参照与范围

| 参照 | 对照的实际能力与本项目范围 |
| --- | --- |
| [OpenEXR · Interpreting Deep Pixels](https://openexr.com/en/latest/InterpretingDeepPixels.html) | 参考点、体样本和等密度分割。这里固定单 alpha、线性 Rec.709 和显式共深面排序，提供自说明 JSON/gzip 交换。没有 EXR 读写。 |
| [OpenImageIO · ImageBufAlgo](https://openimageio.readthedocs.io/en/stable/imagebufalgo.html) | 对照 deep_merge、deep_holdout、flatten 三步，保留中间深图并导出线性 RGBA。OIIO 还具备生产格式和额外通道支持。 |
| [Foundry Nuke · DeepMerge](https://learn.foundry.com/nuke/content/reference_guide/deep_nodes/deepmerge.html) | 采用实心前景 holdout 和插入深图的工作情境。这里通过命令和光线明细检查遮挡；半透明体积遮罩及节点图属于能力差距。 |

批次协调与立项为 Codex 主智能体，数值内核、CLI、原创输入、成品图和验证由 P13 项目负责人 agent 实作。阶段记录见 [迭代日志](iterations.md)。
