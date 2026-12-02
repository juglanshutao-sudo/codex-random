# 双目刻片 · Stereofold

把一张亮近暗远的深度图印成一幅平视随机点立体图。纸面上是六色水纹，放松双眼，透过纸张看，就能从细点中辨出浮雕。随附原创印刷样张《海月》、制版源图和验图工具。

[下载《海月》印刷 PDF](examples/pelagic-bell/sheet.pdf) · [原尺寸 PNG](examples/pelagic-bell/art.png) · [查看深度底稿](evidence/depth-key.png) · [打印三层校准版《测深阶》](examples/fathom-steps/sheet.pdf)

![《海月》实际 PDF 的栅格预览，两枚凝视点在图面正上方，25 毫米校准尺在下方](evidence/print-preview.png)

## 印一张，或换一块底版

直接下载 PDF，在打印对话框选「实际大小 / 100%」。示例纸型是横向 A5，也可在更大的纸上按原尺寸居中。用尺量右下角两端，应为 25 mm。两枚定位点间距为 24.13 mm。以约 40 cm 观察，放松视线，如同看向纸后。看见三点时保持视向，把注意力稍稍移到图面。要看底稿，可以打开上方的深度图。

制作新作品需要 Python 3.10+、Pillow 和 ReportLab。以下命令从项目目录运行，输出路径必须是新目录。

```sh
python3 -m pip install -r requirements.txt
python3 stereofold.py demo prints/bell
python3 stereofold.py verify prints/bell
python3 stereofold.py render my-depth.pgm prints/relief --seed 27 --palette lichen --title "山脊"
```

在绘图软件中，先用深灰铺底，再用宽阔的浅灰形状画出主体。浅色渐变会隆起，硬边会产生断层。导出 P2 或 P5 灰度 PGM，尺寸即点图尺寸。工具读取单帧 1–65535 最大灰阶，线性解释灰阶数值；接受 8 位、16 位大端二进制及带注释的文本文件。单幅最多 600 万像素，文件上限 48 MB。若手里是普通照片，需先画出距离图，明暗照明不能直接表示景深。

- 用 `--seed` 换纸纹，`--palette lagoon|lichen|ink` 换油墨。相同环境、源图及参数可逐字节重印 PNG 和 PDF。
- 用 `--dpi` 控制每英寸点数。示例 840 × 396 像素在 120 dpi 下覆盖 177.80 × 83.82 mm。增加 DPI 会缩小图面并增加一个视差周期占用的点数。
- 用 `--eye-mm 63 --view-mm 400 --near-mm 115 --far-mm 250` 校准观测。近、远两个距离均从纸向后量。缩小远近间距可减弱浮雕起伏。画面应至少容纳两个远景周期。
- 每个输出目录含 `sheet.pdf`（纸样）、`art.png`（原尺寸点图）、`depth.pgm`（原始文件）及 `report.json`（参数、源图摘要、几何诊断）。先写入临时目录，全部成功才发布。
- 修改点图后用 `python3 stereofold.py verify prints/relief --art retouched.png` 检验。退出码 0 表示校样与底稿几何一致且备选位移可区分，1 表示未通过校样，2 表示输入或配置有误。校验要求无损像素，纸张缩放、喷墨混色及个人观看效果会受实际环境影响。

## 单看点图，能找回多少浮雕？

```sh
python3 stereofold.py reveal examples/pelagic-bell/art.png prints/bell-check --near-px 66 --far-px 114
```

此命令只读取点图和整数位移搜索区间。自制印版可在报告的 `print.near_shift_px`、`print.far_shift_px` 取得两端值。区间内每个整数位移都参加局部配对，使用原尺寸无损图。输出的 `recovered.png` 越亮表示位移越小，透明区域含边缘、细节过密或候选评分相近处。`shifts.png` 是 16 位测量图，非零值直接表示位移像素数。`confidence.png` 的亮度表示第一与第二候选的同色率差值，`recovery.json` 记录搜索参数与有效范围。[实际恢复图](examples/bell-recovery/recovered.png) · [置信差图](examples/bell-recovery/confidence.png)

想观察台阶边界时，先用《测深阶》。它有 80、100、120 像素三个台阶；在 101.6 dpi 下分别对应纸面 20、25、30 mm。印刷 PDF 后量取校准尺，再运行以下两条命令比较每个平面的匹配强度与盲估结果。

```sh
python3 stereofold.py verify examples/fathom-steps
python3 stereofold.py reveal examples/fathom-steps/art.png prints/gauge-check --near-px 80 --far-px 120
```

`verify` 逐一核对底稿中所有可见点对，再抽样检验各层最有竞争力的备选位移。`consistent` 表示满足这些已知约束；`mismatch` 表示至少一对颜色不符；`ambiguous` 表示重复纹理也支持其他位移；`insufficient` 表示有效样本不足。`nonopaque` 表示存在透明或半透明像素，须先在选定纸色上完成合成。`low_contrast` 表示可见色差未达到本工具的数值门槛。稀有层见 `untested_shifts_px`，这些层没有足够的独立位移对照。单张图上的局部盲估仍可能误判。12 个成品与反例及误差分母见[校样试验](docs/print-checks.md)。

## 结果与复现

《海月》采用背景水纹、八条逐渐变细的触腕及带凹槽的钟形体。V1 在解码后的 PNG 上核对了 256,946 个可见点对，全部同色；右端错移一个像素后同色率为 16.682%。31,388 个遮挡中心和 44,306 个越界中心被剔除。该度量验证图像中的编码，与人眼观感分开记录。

```sh
python3 experiments/v0_projection.py
python3 -m unittest discover -s tests -v
python3 stereofold.py verify examples/pelagic-bell
python3 experiments/plate_trials.py
```

[设计、参照与工作流](docs/design.md) · [阶段记录](STAGES.md) · [V0 原始结果](evidence/v0-projection.json) · [V1 点对实测](evidence/v1-verification.json) · [许可证](LICENSE)

项目批次 20261202-8fd9f3ac07，P16。负责人 `/root/p16`。源码与原创示例采用 MIT 许可。

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P16/)
