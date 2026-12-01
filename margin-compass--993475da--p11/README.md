# Margin Compass · 扫描页纠偏台

扫描编辑可以在本机打开一页印刷品，查看模型估计的倾角与校正预览，确认或覆盖角度，再从原图导出全分辨率 PNG。训练好的模型随项目提供。估角、复核与导出均可离线运行。

![原创印刷间交接单，左侧为扫描页，右侧为校正预览](example/review/preview.png)

这张原创交接单在生成时向左旋转了 3.2°。模型估计为 +3.2084°，示例复核记录选用已知的 +3.2°。导出程序对源文件施加 −3.2° 旋转，将 860 × 1000 图像扩为 916 × 1048，保留边角。[原始扫描页](example/press-sheet.jpg) · [校正 PNG](example/final/corrected.png) · [复核记录](example/review/review.json) · [导出记录](example/final/provenance.json)

## 运行

在本项目目录使用 Python 3.10 或更高版本。已配置依赖的环境可直接从第二条命令开始。包清单支持通过本机 wheel 仓库安装。普通推理无需加载训练字体。

```sh
python -m pip install -r requirements.txt
python -m margin_compass inspect example/press-sheet.jpg --out my-review
python -m margin_compass export example/press-sheet.jpg my-review/review.json --out my-final --reviewer "Lin" --accept
```

打开 `my-review/preview.png`，对照两边的文字基线。`review.json` 的 `source_skew_ccw_deg` 表示原图倾角，逆时针为正。源图中一行字从左向右上扬时，输入正角度。要改用自己测得的角度，选择一个新的输出目录。

```sh
python -m margin_compass export example/press-sheet.jpg my-review/review.json --out my-adjusted --reviewer "Lin" --angle 3.2 --note "按正文基线复核"
```

输出目录含 `corrected.png` 和 `provenance.json`。记录包含输入、模型、复核记录与输出的 SHA-256、建议角、确认角、实际旋转方向、操作者和理由。源文件字节变化会使旧复核记录失效。每次导出都从原图重新采样一次。输入可用单页 PNG、JPEG、TIFF 等 Pillow 支持的栅格格式；EXIF 方向会先归一化，透明像素合成于白底，输出为 RGB。多页 TIFF 需要先拆页。输出按像素保存，专业印前所需的 ICC、DPI 等元数据应另行管理。

## 何时需要人工判断

自动估角面向接近水平、单一主方向的深色印刷文字，训练角度为 ±5.8°。程序检查笔画连通域、投影峰强度、可见行数与上下半页的一致性。`suggested` 可由操作者接受或覆盖。`review` 要求明确提供确认角和理由；对于有意留白的页面可输入 0°。诊断是启发式信号，尚未校准成置信概率。

| 复核原因 | 如何核对 |
| --- | --- |
| `insufficient_text` | 有效笔画太少，预览保留原图；查看是否为空白、插图或稀疏题签。 |
| `weak_line_structure` | 行投影缺少清晰峰值，或峰数不足；核对是否存在可读正文基线。 |
| `bands_disagree` | 上下半页估角相差超过 1.5°；检查拼页、局部歪斜或多方向排版。 |
| `range_limit` | 峰位接近边界或估计超过 ±6°；检查原始朝向、扫描范围和主文字方向。 |

书脊弯曲、透视变形、横竖混排和具有重复纹理的图案可能需要人工判断。单一旋转无法纠正局部弯曲。表中列出的表现来自生成页和一个实际扫描样本；真实馆藏的总体误差尚待带真值的独立样本验证。

## 训练、对照与复现

V0 在 −7° 至 +7° 之间按 0.5° 扫描候选角。程序将局部背景校正后的笔画像素投影到行上，根据相邻行墨量差的平方和选择最清晰的一组基线。V1 从同一条响应曲线取得离散峰、局部重心和抛物线顶点，用带已知角度的 96 张原创页面实际拟合岭回归。模型以可读 JSON 保存权重、截距、字段顺序、训练分组和版本。

| 独立留出集，40 张 | 平均绝对误差 | P95 绝对误差 | 最大绝对误差 |
| --- | ---: | ---: | ---: |
| 保持原倾角，校正量为 0° | 2.6898° | 5.0952° | 5.6970° |
| V0 离散投影峰 | 0.1222° | 0.2540° | 0.3120° |
| 未拟合的局部重心 | 0.0441° | 0.1549° | 0.1810° |
| 未拟合的抛物线顶点 | 0.0367° | 0.0950° | 0.1479° |
| V1 岭回归 | 0.0523° | 0.1515° | 0.2013° |

独立评审提出了两种连续峰值基准。40 页冻结留出集上，抛物线顶点的平均误差低于岭回归。训练模型的改善仅相对于粗网格成立；评估过程保留原模型，逐页披露四种预测值。

训练集使用 DejaVu Sans/Serif 与 memo/index 版式，种子 1031–1126。评估程序读取冻结模型，使用 Liberation Serif/Mono 与 columns/dispatch 版式，种子 73657–73696。三个分组均隔离；所有 40 页都给出了建议角。双栏的 20 页平均误差为 0.0805°，分段版式的 20 页为 0.0240°。两组共用合成词句生成器，因此这些结果只量化同一生成过程内的迁移。[逐页角度、诊断与基线](evidence/holdout.json) · [模型](model/angle.json)

以下命令需本机安装上述四款 TrueType 字体，默认递归查找 Linux 的 `/usr/share/fonts/truetype`；可通过 `--font-root` 指定其他目录。

```sh
python -m margin_compass train --out trained.json
python -m margin_compass evaluate --model trained.json --out evaluation.json
python -m unittest discover -s tests -v
```

## 实际扫描验证

scikit-image 0.25.2 的 `page.png` 是明暗不均的 384 × 191 印刷页。冻结模型估计原图为 −0.4990°。为测试覆盖路径，回放脚本将建议角取整至一位小数，确认 −0.5°，写出 PNG 后重新打开并核对哈希。导出页的模型读数为 +0.0207°。该样本没有公布的绝对角度，所以此读数只能检查工作流的一致性。

在原图上分别施加 −3°、−1.5°、+1.5°、+3°，比较估值的变化量与已知增量。四次变化量误差的绝对值均小于 0.054°。原图与衍生图未随项目分发。取得上游原始文件后可完全离线重放；仓库内演示图为本项目的原创文本与排版。[实图实验记录](evidence/real-scan.json) · [上游原图](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/page.png) · [原创示例生成器](example/make_source.py)

```sh
python -m margin_compass.probe /path/to/scikit-image/page.png --out scan-check.json
```

## 需求与技术来源

- Tesseract 文档指出页面偏斜会影响文字行分割。扫描编辑在送入识别前有明确的几何检查需求。[Tesseract 图像质量指南](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html#rotation--deskewing)
- OCRmyPDF 将小幅偏斜修正和整页方向旋转设为两个独立操作。这决定了本工具的工作角度与输入约定。[OCRmyPDF Cookbook](https://ocrmypdf.readthedocs.io/en/latest/cookbook.html#correct-page-rotation)
- Leptonica 的 skew 实现说明了相邻行像素数差的平方和如何用于衡量扫描文本的对齐程度。本项目独立实现投影特征，使用已知角度学习连续估计。[Leptonica skew.c](https://github.com/DanBloomberg/leptonica/blob/master/src/skew.c)
- scikit-image 将其真实印刷页用于演示背景照明不均的问题。此页用于独立实图回放，原始真值保持未知。[scikit-image 0.25.2 数据目录](https://scikit-image.org/docs/0.25.x/api/skimage.data.html#skimage.data.page)
