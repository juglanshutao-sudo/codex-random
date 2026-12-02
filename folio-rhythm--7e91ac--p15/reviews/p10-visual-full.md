# P10 独立盲看与制版审查 · P15 V1

冻结提交 457791157115e4cd982878cf8f316205bb25ab5b。P10 未参与设计或实现；在 /tmp/p10-research/p15-v1 的冻结副本执行。

**盲看。** 先打开榅桲、天蛾两张 preview.png，再读作者说明和程序。榅桲果实的黄橙色与斜枝给出了方向性，能从一个果柄看出滑移或翻转。标本画、学名与大面留白很像真正可供物色花边的样本；页底的 20 mm 横尺可供复印核对。天蛾翅膀接近双侧对称，在小图上 cross mirror 与某些平移片段较难凭肉眼区分。切口处故意留下的极细半叶很难辨认出所属重复单元。码名可以用于选版，有生成轴线、节距界线或翻面轨迹的单独样页会更适合教学和比对。

**实际工作流。** `python -B -m unittest discover -s tests -q` 得 6 项通过。`python -B print_edition.py /tmp/p10-research/p15-book motifs/quince.svg motifs/moth.svg motifs/briar.svg` 得 3 页；pdfinfo 报 595.276 × 841.89 pt，榅桲预览逐字节相同。读过群闭包、邻区拓印和 clipPath 生成，适合复用矢量单元。另跑 `python -B frieze.py motifs/quince.svg /tmp/p10-research/p15-examples --pitch 18 --length 118`；将实际单元 PNG 横排 7 次再裁到 1180 px，和 118 mm 成品渲染比较。在白纸上对所有 RGB 通道而非只对轮廓比较，p11g、p2mm 平均绝对色阶差分别为 0.00180、0.00095（0–255），墨迹上超 4 色阶的比例为 0.086%、0.014%。非整节距的实际栏宽可用。

**必须修正的排版反例。** 将合法榅桲 SVG 的 title 替换为 20 个 W、desc 为 36 个 W。照常生成 specimen.svg，为两文字及肖像背景临时标上 id 后执行 `inkscape specimen.svg --query-all`。实际 CSS px 的 x/width 分别为标题 40.868/553.527、学名 49.1783/817.395、肖像面板 520.63/227.717。标题和学名均伸入面板，学名越过 A4 纸右缘 793.70 px。面板后绘，文字直接被盖住。这两字段的字符数均在 CLI 承诺范围内。按真实占宽换行或调整字号，对可接受字符范围回读输出实际字框。极端节距 60 mm、栏宽 5 mm 的单元尺寸分别为 60×40.8、5×40.8 mm，符合文档。未在实体印厂或其他排版软件内核验。
