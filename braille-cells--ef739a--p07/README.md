# 触点制版 · Braille Cells

把几何配方绘成六点盲文图形，再按压印机每页可容纳的单元数分片。配方使用点坐标，可存档、复制、改动。校样保留完整画面，分页文件保留全部空白。教师可以用示例让学生从两个上游观测站沿河找到汇流点，再到达下游的方框。东南角的单点用于核对末页的方向。

## 制作一张图

需要 Python 3.10 或以上。命令从本目录运行。导出目录须为新名字，父目录须存在。

```sh
python3 plot.py examples/confluence.plot river-output
cat river-output/proof.txt
cat river-output/layout.tsv
python3 readback.py river-output/sheets.pef river-output/proof.txt --dots 53 31
```

双汊河共有 119 个凸点。配方中的 `sheet 16 6` 表示每张单面纸的可压印区为 16 个单元宽、6 行高。成图占 2 列 × 2 排纸。每一排从左到右，接下来向下另起一排。将 `sheet` 改为压印机实际支持的行列数，再用新目录名导出。成品示例见 [配方](examples/confluence.plot)、[整图校样](examples/confluence/proof.txt)、[PEF](examples/confluence/sheets.pef) 和 [拼版表](examples/confluence/layout.tsv)。

## 绘图配方

UTF-8 文本。每行一条指令。空行与以 `#` 开头的整行注释会跳过。先给出 `title`、`canvas`、`sheet` 各一次，次序自由，再绘制图元。原点为左上角，x 向右、y 向下，坐标从 0 起，均为整数。图元叠加，共同点只抬起一次。

| 指令 | 作用 |
| --- | --- |
| `title 任意标题` | 写入 PEF 题录；正文使用几何图形 |
| `canvas 宽 高` | 点坐标画布，最大 1024 × 1024 点 |
| `sheet 列 行` | 可压印区，以单元计，最大 160 × 120；最多 1024 页 |
| `point x y` | 凸起一个点 |
| `line x1 y1 x2 y2` | 两端均含的整数直线 |
| `path x1 y1 x2 y2 x3 y3 …` | 用连续线段连接至少两对点 |
| `box x1 y1 x2 y2` | 对角点给定的矩形外框 |
| `ring cx cy r` | 中点圆光栅化的空心圆，r=0 得到中心点 |

整图按 2 × 3 个逻辑点打包为一个字符。每个单元左列从上到下为 1、2、3，右列为 4、5、6。线段用整数 Bresenham 算法，遇到相同距离按规范化端点方向选格。画布尺寸允许奇数，末单元和末页统一补空。配方含越界坐标时会报告行号。

## 查看与核对

- `proof.txt` 中每个字符对应一个六点单元，包括空单元 U+2800。用支持盲文字符的等宽字体查看。保留行尾空字符。
- `sheets.pef` 保存 PEF 2008-1 XML，含题名、原始配方字节的 SHA-256 标识、媒体类型。单面、零附加行距，逐页填满可压印区。使用相应 PEF 转换器和驱动送至设备。实际图形会受到单元间距、四点高的 PEF 行距与硬件纸张边距影响。
- `layout.tsv` 给出成品纸序、拼装行列（从 1 起）、该页第一个逻辑点与凸点数。可按打印顺序摆放校对。
- `readback.py` 读取本项目生成的单卷整页档案，依据 Unicode 字符名反解点号，逐单元比较整图和页边空位。可选 `--dots 宽 高` 额外检查末单元内的补空。数字校样证明点位映射；未在压印机上进行出纸或读者触读验证。

## 复现

```sh
python3 evidence/spike.py
python3 -B -m unittest -v
python3 readback.py examples/seam/sheets.pef examples/seam/proof.txt --dots 9 7
```

[原始记录](evidence/) · [需求与参照](EVIDENCE.md) · [迭代](ITERATIONS.md)。项目 P07，负责人 `/root/p07`。绘图源、原始配方和示例输出由本项目创作；Python 标准库提供 XML 与 Unicode 支持。

### 给拼页的人一张可视装配图

`python3 assembly.py examples/confluence/sheets.pef examples/confluence/proof.txt my-key.svg` 先从 PEF 独立读回图点，与文字校样逐格核对，再绘制每张压印纸对应的点位。图中单元内与单元间使用不同间距，保留末页空白、纸张编号和排放顺序。需要新输出路径。图示用于拼页和校对；实际点距取决于压印机。[四张纸的溪流图](examples/confluence/assembly.svg) · [跨六张纸的边界例](examples/seam/assembly.svg)
