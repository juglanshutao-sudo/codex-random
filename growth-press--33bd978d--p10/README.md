# 生长版画 · Growth Press

同一圈线在三个时刻留下三张印样。在《Fault Garden》中，第一张还能辨认出环的中心，到第三张，逐渐伸长的轮廓已经挤出密集的褶皱。每张印样里，褐红色画出当前轮廓，深灰色保留之前 140 步的笔迹。三张图使用同一原点与比例，大小可以直接比较。

![种子 731 在第 160、320 和 480 步的实际 SVG 印样](examples/proof.png)

[打开可放大的横向印样](examples/fault-garden/proof.svg) · [查看第三张独立印版](examples/fault-garden/plate-03.svg)

## 印一组自己的作品

在本项目目录使用 Python 3.12。复验环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。生成器离线运行；首次安装数值库需要这些包或本地缓存。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B press.py my-edition --recipe examples/night-reef.json
```

打开 `my-edition/proof.svg` 查看全套。以同一配方更换种子，再从新目录的配方重印，可以比较不同母线或保存一套定稿。

```sh
python -B press.py second-edition --recipe my-edition/recipe.json --seed 1709 --title "Salt House"
python -B press.py reprint --recipe second-edition/recipe.json
diff -qr second-edition reprint
```

不带 `--recipe` 时使用《Fault Garden》的默认值。命令行选项覆盖配方中的相应字段。输出目录请使用新名称；输入验证和临时目录发布可保留先前的成品。

| 可调项 | 范围和效果 |
| --- | --- |
| `--seed` | 0–4294967295 的整数，控制初始扰动与生长场相位。 |
| `--rate` | 0.002–0.008，每步的基准材料增长率。提高数值会使褶皱提早出现。 |
| `--reach` | 6–16 个模拟长度单位，控制点间排斥距离及拥挤状态下的增长余量。 |
| `--mold` | `oval`、`round`、`capsule` 指定椭圆约束的长短轴。胶囊模在水平方向保留更长的空间。 |
| `--moments` | 1–6 个严格递增的整数，取值 0–600，如 `--moments 40 180 370 540`。时间 0 仅有初始轮廓。 |
| `--ink`、`--title` | `oxide`、`lichen`、`nocturne` 三种纸墨组合；作品名 1–28 个可打印字符。 |

## 输出与套准

每个时刻生成一张 148 × 210 mm 的彩色 A5 成品 `plate-NN.svg`，以及两张等大的透明单色阳片。先输出 `film-NN-key.svg` 的历史刻线，再输出 `film-NN-edge.svg` 的当前轮廓；两片均按原尺寸正向导出，使用相同的三个十字套准标记。每种颜色的实际色值在对应 SVG 的 `desc` 中。纸色、标题和图注属于展示版，阳片只包含图像与标记。阶段 0 的历史阳片仅含套准标记。

![第三印版的深色历史刻线、轮廓墨与两者叠印的实际导出局部](evidence/separations.png)

`proof.svg` 按顺序排出全套时刻。`recipe.json` 保存完整参数；`manifest.json` 给出各时刻的顶点数、模拟折线周长和每份 SVG 的 SHA-256。在同一受测数值环境中，重印可逐字节复核。SVG 文字使用本机字体，不同阅读器的字形和抗锯齿可能有差别。

[另一个种子的晚期印版《Night Reef》](examples/night-reef.png) · [生成它的配方](examples/night-reef.json)

## 生长是怎样发生的

初始的 44 个顶点围成带扰动的椭圆。每条边的自然长度随位置而增长，实际长度与自然长度之差形成弹力；相邻两边调节弯曲，近邻搜索负责计算非相邻节点的排斥。足够长且已经伸展开的边一分为二，两半继承其材料。模具越满，材料增长越慢。每步检查非相邻线段的接触，必要时减半位移，保留可接受的闭合轮廓。

画面以二次贝塞尔曲线平滑每个离散时刻，用同一变换将近期轮廓套印。时间层之间的重叠构成明暗与纹理。拥挤测试统计离散中心折线的交叉；艺术印样中的时间层会相互覆盖。这里的长度与时间属于模拟，作品未进行物理印刷、纸张套准或制版材料测试。套版前应按所用介质检查最细线宽，默认单幅原尺寸的最细历史线约 0.08 mm。

## 复验

```sh
python -B -m unittest -v
python -B evidence/spike.py
python -B evidence/stress.py
```

七项自动测试覆盖种子与增长率、极端参数、边界、非相邻线段接触、两阳片几何重组、长标题、输入错误、文件写保护和命令行重印。V0 技术验证、独立评审、参照研究及实测差异见[研发记录](evidence/stages.md)。代码、参数、版式与作品均为本项目原创，未嵌入外部字体、图片或第三方示例代码。NumPy 和 SciPy 通过各自的 BSD 许可发布，运行时使用本地安装的版本。
