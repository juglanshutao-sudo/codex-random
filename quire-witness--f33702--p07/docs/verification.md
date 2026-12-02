# 复核卡

在项目目录运行 `python3 -B -m unittest discover -s tests -v`。需要 Python 3.10 或以上，测试不联网。以下预期可先写在纸上，再逐项打开导出文件检查。

| 输入或操作 | 独立可判定的预期 |
|---|---|
| examples/cabinet.json | 先画 7 条位置线。添 1–6 折，2–5 的旧纸折；第 5 位覆盖独立新叶。另以铅笔虚线连 3–4。末位缺失。故 6 现叶、8 材料节点、2 实线、1 虚线、5 个现存对开。 |
| 查询 22b、5.original | 第一查得到现叶 singleton，无对叶；第二查所对应的 R2 展纸面为 5.original.v 与 2.r，另一面为 2.v 与 5.original.r。 |
| Jesus College MS Q.D.2，11 帖 | 公开馆目四位缺第 2 位，f.72 是位 3，71v 对 72r 时介入缺位 2。对叶未指明。 |
| Cambridge UL MS Nn.2.41，53 帖 | 馆目为八位缺 1、7，另表给缺叶编号 503 与 509。第 7 位在现叶查询中缺席；缺叶查询可回到该位和两条馆目出处。 |
| 冲突与竞争判断 | 已有 2–5.original，再写确证 2–4 时报错。两个未确证的候选允许共存。将其中一条改为已确证则报出冲突。 |
| 文件与编号边界 | 无效 JSON 键、覆盖已有导出目录、查询无结果各触发规定退出码；重复现叶码须返回全部匹配。新包和所附包用输入快照逐文件字节对照。 |
| 长帖 | 人工构造位 1 至 26，令 i 与 27−i 相连，计 13 对。每页至多 10 材料、8 条关系，分 5 页；并集恰含 13 对。中页有穿越上沿和下沿的连线和箭头。 |

纸面另用 Inkscape 1.4 将馆藏单页和长帖中间页导出 PDF，用 pdfinfo 检查两者均 1 页 595.276 × 841.89 点，再经 pdftoppm 栅格化目检。长帖的 8 个箭头并列，右侧材料标注与下方关系表分离。数字 509 前的 † 与空心点均保留。此为渲染纸面测试；未做纸本装订实测。运行例：

```sh
inkscape evidence/nn241/q001-01.svg --export-filename=/tmp/quire-print.pdf
pdfinfo /tmp/quire-print.pdf
pdftoppm -scale-to 800 -png -singlefile /tmp/quire-print.pdf /tmp/quire-print
```

Inkscape 和 Poppler 仅供可选的印前核验，CLI 无需安装它们。

