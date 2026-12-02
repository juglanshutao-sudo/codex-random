# Loom Lift · 经纬提综单

把 WIF 1.1 织谱变成能在织机旁逐梭打勾的 A4 纸单。输入同时带有直接提综和踏盘系结时，两路计算必须在每梭、每片综上一致。组织图和浮线坐标均使用原 WIF 编号，遇到过长浮线可查回穿综、踏盘和系结的具体行。

[打开 21 梭提综单](examples/packet/pick-sheet.pdf) · [查看组织图](examples/packet/drawdown.svg) · [下载示例织谱](examples/point-sampler.wif) · [查看浮线坐标](examples/packet/floats.csv)

![第一张实际 PDF 纸单，经 Poppler 栅格化](evidence/pick-sheet-page-1.png)

## 上机前使用

需要 Python 3.10+ 和 ReportLab。以下命令在项目目录运行。输出目录应使用新名称，每次运行会生成一份完整的织单包。

```sh
python -m pip install -r requirements.txt
python loom_lift.py examples/point-sampler.wif --out my-sampler --mode repeat --limit 2
python loom_lift.py examples/point-sampler.wif --trace 1 12
```

1. 从示例或自己的 WIF 开始。查看命令输出的四项最长浮线，以及超过阈值的段数。阈值单位为交叉点数，长度恰好等于阈值的段不列入警报。
2. 打开 `drawdown.svg`。从左到右数经端，从上到下数梭，深格表示经在正面，浅格表示纬在正面。与织机上的左右排列核对后再使用。
3. 在 `floats.csv` 查目标段。示例首条是反面纬浮线，第 1 梭从第 12 经端跨接到第 2 经端，经过 12、1、2 三个交叉点。用 `--trace 1 12` 可看到轴 2、正面经纱，以及第 39 行穿综、第 71 行直接提综、第 48 行踏盘与第 42 行系结。
4. 打印 `pick-sheet.pdf`。每页最多 20 梭，每行列出需要处于上方的综片，踏盘谱还列出需同时踩的踏盘。横杠连接连续编号，逗号分隔独立号码。`none` 为空集合，`n/a` 表示该谱仅给直接提综。编织后可在首列勾记。
5. 留存 `summary.json` 和原文件。摘要记录源文件 SHA-256、编码、轴数、阈值和每一面每一方向的最长段及首个实例。电子提综单 `picks.csv` 保留每梭的来源记录。

| 审计模式 | 适用情形 | 实际边界 |
| --- | --- | --- |
| `finite`（默认） | 当前图样只织一次 | 两向在边缘截断 |
| `repeat-picks` | 保留布边，反复织同一梭序 | 仅首尾梭相连 |
| `repeat-ends` | 横向重复穿综，梭序只织一遍 | 仅首尾经端相连 |
| `repeat` | 在两向平铺组织单元 | 两向均相连 |

经浮线（`warp`）的 `thread` 是经端号，起止是梭号。纬浮线（`weft`）则相反。两端都是包含端点。`seam` 跨越文件首尾，起号大于止号。`edge` 接触有限边缘，`within` 在单元内部，`unbounded` 表示该方向按指定条件无限重复时整根纱没有交织。恒定行或列的有限图样只按实际长度报告。

## 文件支持与诊断

- 接受 UTF-8（可有 BOM）和 Latin-1、分号或井号开头的整行注释、大小写不同的键与段名。按实际段内容重建织谱。有些导出器的 `[CONTENTS]` 会漏列结构段，织单不依赖此索引。
- 需有 `[WIF]Version=1.1`、轴数、经纬数和逐经端单轴穿综。`[LIFTPLAN]` 与 `[TREADLING]` 加 `[TIEUP]` 可独立或共存。踏盘可同时踩多只，动作轴取并集。上开口动作轴上升，下开口动作轴下降，纸单统一列物理处于上方的综。省略 `Rising Shed` 按上开口解释。
- 结构集合使用逗号分隔的轴号或踏盘号。提综、踏盘、系结的缺行、空值和单独的 0 视为空集合。穿综逐端必须唯一且完整。超范围编号、重号、模糊双表示或缺一半的踏盘编码报错并返回状态 2。
- 文件最大 4 MiB，至多 64 片综、64 踏盘、每向 4096 个交叉点且总面积不超过 1,048,576 格。处理以结构为准，配色、线密度、材质、私有扩展和多轴穿综均不用于计算。阈值由织工按用途选择。当前验证覆盖数字织谱，纱线张力、缩绒和实物织机行为仍需试样。
- 输入错误可直接修正原 WIF 后重试。目标目录已存在时会报错，意外写入失败时清理临时目录。

## 验算与外部参照

测试环境为 Python 3.12.14、ReportLab 4.4.9、Pillow 13.0.0、Poppler 25.03.0。运行测试需要 Pillow 和可执行文件 `pdftotext`（Debian/Ubuntu 的 `poppler-utils`）。生产转换只需前两项中的 Python 与 ReportLab。下列命令验证整份外部织谱、PDF 分页、浮线接缝和定位。

```sh
python tests/check.py
python tests/trace_and_edges.py
python loom_lift.py examples/weaveDraft-twill.wif --out my-twill --mode repeat --limit 2
```

| 参照与使用依据 | 本项目的对照与差距 |
| --- | --- |
| [Handwoven 的 WIF 操作指南](https://longthreadmedia.nyc3.cdn.digitaloceanspaces.com/handwoven/WIF_FAQs.pdf) 用下载、打开和打印来支持上机工作 | 纸单按梭勾选并保留 SHA-256，对应同一谱的电子记录。尚未在织机旁实测纸面可读性。 |
| [WeavePoint V6 手册](https://www.avlusa.com/downloads/WeavePoint%20V6%20Manual%20%282004%29.pdf#page=20) 说明商业软件对双编码的支持 | 强制两路逐轴核对，特别覆盖一格冲突。没有编辑、着色和商业软件专属结构的兼容承诺。 |
| [weaveDraft 结构分析示例](https://cloud.r-project.org/web/packages/weaveDraft/vignettes/weaveDraft.html) 提供 24 × 24 的 2/2 斜纹与最大浮长数值 | 原样读取其范例，使用闭式斜纹公式逐格核验重开的 SVG，正反经纬最大长度均为 2。未建模线色、纱线厚度或物理强度。 |

目录内 `draft.py` 负责读谱与溯源，`floats.py` 扫描两面的连续段，`sheets.py` 生成 PDF 和 SVG，`loom_lift.py` 是命令入口。[阶段证据](ITERATIONS.md)列出命令、原始结果与待独立复验事项。

## 来源与授权

源码、自编样谱、组织图和输出示例采用 [MIT](LICENSE)。外部样谱 [weaveDraft 0.1.0 / twill_2_2.wif](https://github.com/cran/weaveDraft/blob/master/inst/extdata/twill_2_2.wif) 作者 Mark Joshua R. Secretario，2026，MIT。文件保持原始字节，测试复核 Git blob `bf68715eb9494ab2c4763178de072f95a3147524`。[包许可声明](https://github.com/cran/weaveDraft/blob/master/DESCRIPTION)

项目负责人为 20261201-7f42d6a9/P08/lead。使用 Python 标准库、ReportLab 制版、Pillow 解码和 Poppler 重开输出，依照 verification-before-completion 的方法执行验收。

[独立审查、发现的问题与复验](reviews/README.md)
