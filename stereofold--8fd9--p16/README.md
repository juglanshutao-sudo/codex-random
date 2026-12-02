# 双目刻片 · Stereofold

把一张亮近暗远的深度图印成一幅平视随机点立体图。纸面上是六色水纹，放松双眼，透过纸张看，就能从细点中辨出浮雕。随附原创铜版样张《海月》、制版源图和验图工具。

[下载《海月》印刷 PDF](examples/pelagic-bell/sheet.pdf) · [原尺寸 PNG](examples/pelagic-bell/art.png) · [查看深度底稿](evidence/depth-key.png)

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
- 修改点图后用 `python3 stereofold.py verify prints/relief --art retouched.png` 检验。退出码 0 表示对应像素及错位对照通过，1 表示图样不符，2 表示输入或配置有误。校验要求无损像素，纸张缩放、喷墨混色及个人观看效果会受实际环境影响。

## 结果与复现

《海月》采用背景水纹、八条逐渐变细的触腕及带凹槽的钟形体。V1 在解码后的 PNG 上核对了 256,946 个可见点对，全部同色；右端错移一个像素后同色率为 16.682%。31,388 个遮挡中心和 44,306 个越界中心被剔除。该度量验证图像中的编码，与人眼观感分开记录。

```sh
python3 experiments/v0_projection.py
python3 -m unittest discover -s tests -v
python3 stereofold.py verify examples/pelagic-bell
```

[设计、参照与工作流](docs/design.md) · [阶段记录](STAGES.md) · [V0 原始结果](evidence/v0-projection.json) · [V1 点对实测](evidence/v1-verification.json) · [许可证](LICENSE)

项目批次 20261202-8fd9f3ac07，P16。负责人 `/root/p16`。源码与原创示例采用 MIT 许可。
