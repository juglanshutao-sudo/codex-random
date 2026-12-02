# Patch Parlor · 纹理拼接室

选取一小块摄影纹理，保留石子的棱角、草叶的细线和砖缝的方向，把它们拼成一张更大的背景图。输入样本、尺寸和种子可以保存为同一套创作记录。下图的金色线条标出每个成品中实际可见的拼块边界。

![三种照片样本，以及每种样本生成的随机直贴、最小误差切缝和接缝图](evidence/contact-sheet.png)

## 从一张砾石照片开始

使用 Python 3.10+，在本目录运行。输出目录取一个新名字。

```sh
python -m pip install -r requirements.txt
python patch_parlor.py make samples/gravel.png my-gravel --width 460 --height 264 --patch 58 --overlap 14 --candidates 192 --seed 37
python patch_parlor.py replay samples/gravel.png my-gravel/trace.json replayed.png
```

打开 `my-gravel/quilt.png` 取用图像。`naive.png` 是用同一批候选的第一块直接覆盖的对照，`seams.png` 显示最后留下的接缝。`trace.json` 记录每块在输入、输出中的坐标，候选数、接缝路线、误差和像素摘要。回放会核对样本及成品的 RGB 摘要。换种子可以试另一版，修改保存位置可保留之前的方案。

| 材质 | 拼块 / 重叠 | 每步候选上限 | 结果与轨迹 |
| --- | --- | ---: | --- |
| 砾石 | 58 / 14 px | 192 | [成品](examples/gravel/quilt.png) · [轨迹](examples/gravel/trace.json) |
| 草叶 | 52 / 13 px | 192 | [成品](examples/grass/quilt.png) · [轨迹](examples/grass/trace.json) |
| 砖墙 | 100 / 32 px | 700 | [成品](examples/brick/quilt.png) · [轨迹](examples/brick/trace.json) |

自己的照片用 `source` 位置参数替换，支持 Pillow 可读取的不透明图像。处理在 8 位 RGB 下进行。带半透明的素材先合成到想要的底色。裁去地平线、阴影过渡等不具代表性的区域，样本需容纳一个完整拼块。增大 `--patch` 可保留较长结构，增大 `--overlap` 为切缝提供更多绕行空间。提高 `--candidates` 会搜索更多位置并增加耗时。`--tolerance 0.10` 允许从最低重叠误差的 1.1 倍以内等概率抽取，以改变局部构图。输出四周采用普通裁切边界，周期平铺需要另行处理。

## 拼块怎样衔接

按从左到右、从上到下的顺序铺图。候选位置均匀无放回抽取。在已有的上、左区域上累加 RGB 平方差，左上角只计一次。单侧拼缝每步可直行或偏移一格；双侧拼缝从下边与右边对向计算，在重叠方块的对角线上试遍汇合点，从路径总成本中扣除重复的汇合像素。将新块保留在切缝的右下侧。最终图中每个像素均直接来自输入照片。

右缘和下缘按实际可见尺寸裁块并重新计算允许的样本坐标。首块可直接覆盖窄画布，已经被覆盖的尾部不会产生多余拼块。初始样本坐标、候选池与选择随机流完全由种子确定；读取轨迹可跳过重新选样。

## 证据与适用范围

砾石的跨块相邻像素平均 RGB 绝对差从 44.32 降到 19.30，草地从 42.17 降到 22.50，砖墙从 27.11 降到 5.81。这个量按最终实际跨块边数归一化，曲线切缝往往比较长。砖墙中部仍能看到横缝端点和局部转折。需要规则砌筑的场景应同时检查整条灰缝是否延续。[试验条件、算法参照及局限](evidence/review.md)

```sh
python -m unittest discover -s tests -v
python verify.py > my-verification.json
python proof_sheet.py
```

验证程序从命令行重新生成三份完整作品，重开对照、接缝和成品，再由轨迹独立重建成品。按像素和轨迹逐一核对；失败会返回非零退出码。[原始验证数据](evidence/verification.json) · [测试输出](evidence/tests.txt) · [样本来源](samples/SOURCES.md)

## 延续砖墙的长线条

结构明显的样本可用 `--search exhaustive` 检查所有合法原点。下图右上和右下使用相同源位置，可以直接观察切缝对灰缝的影响。五个种子下，全位置搜索把 32 像素砖缝延续率与源图的平均绝对差从 1.77 个百分点降到 0.59 个百分点。

![原尺寸砖墙对比，包含随机直贴、相同选块的硬覆盖及两种切缝](evidence/brick-comparison.png)

```sh
python patch_parlor.py make samples/brick.png brick-full --width 460 --height 264 --patch 100 --overlap 32 --candidates 700 --search exhaustive --seed 17
```

`--lattice auto` 检测水平和垂直重复间距；已知周期时可写 `--lattice 35x49`。未检测到两轴周期时回到普通选样。对示例砖墙，直接全位置搜索取得较低的平均接缝跳变。全搜索会缓存整张源图的频谱，大尺寸来源图可使用默认抽样模式控制内存。无符号 16 位灰度图按满量程四舍五入到 8 位，保留局部曝光范围。浮点和带符号整数图需要先按作者选定的范围导出。[完整比较与重现方式](evidence/iterations.md) · [全搜索成品](examples/brick-exhaustive/quilt.png)

## 独立终验与交付

本批验收所用代码为 `8f6e009fb`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
