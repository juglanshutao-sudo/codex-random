# P08 · 经纬提综单独立产品复核

**通过。** 在声明支持的结构织谱范围内，可以从真实 WIF 生成纸质逐梭单、核验浮线，并追到单个交叉点的原始记录。

独立任务 `/root/review_workflows/P08-product`，冻结修订 `8bfcb9f7a086da176aaec8a9b175b1a1d5e259fb`。Linux x86_64、Python 3.12.14、ReportLab 4.4.9、Pillow 13.0.0、Poppler 25.03.0。私有目录 `/tmp/reviewer-workflows-8b/`。

## 先看纸单

在读说明与源码前用 `pdftoppm -scale-to 1100 -png examples/packet/pick-sheet.pdf sheet` 栅格化并查看实际的两页。第 20 梭上升 2–3、踏盘 2；翻页后第 21 梭上升 3–4、踏盘 3。逐行方框便于返回到下个未打勾的位置。两页均有页序、梭号范围和物理上升约定。纸面不含穿综映射，单靠这两页无法回答某经端在上或在下，需联用原谱或电子定位。尾页仅一梭、标题显示 21–21，仍能正确衔接。**低，改良建议。** 页脚只有摘要前缀作为织谱身份，混放多个近似织样时，建议在页眉或页脚加入源文件名，并列出定位命令。

## 实际生成、核对与恢复

- 实读 `draft.py`、`floats.py`、`sheets.py` 与命令入口。在独立空目录执行 `python loom_lift.py examples/point-sampler.wif --out packet --mode repeat --limit 2`。重新打开 PDF、CSV、JSON 和 SVG 内嵌的 PNG，目录内五个文件均与分发包逐字节一致。用 Poppler 抽字，两页分界正确。21 行 picks.csv 与实际逐梭工作流相符。
- 对同一 12 经端 × 21 梭点纹样，分别运行 finite、repeat、repeat-picks、repeat-ends。先由独立的踏盘表及穿综列生成理论组织图，逐格与 SVG 中的 252 个像素比较。再以独立的逐坐标“色值发生改变时起算”算法，在指定轴处理循环并识别恒定无限段，对每个输出记录的面、纱向、纱号、首末交点、长度及位置全部比较。四个文件超过 2 交点的记录数依次为 69、80、69、80，记录集合全部一致。完整步骤见本次私有复核脚本 `/tmp/reviewer-workflows-8b/probe08.py`。
- `python loom_lift.py examples/point-sampler.wif --trace 1 12` 得经在上、综 2，读取穿综、直接提综、踏盘及系结的第 39、71、48、42 行。另一交点 `--trace 21 1` 得纬在上，原始行号为 28、91、68、44。逐条打开 WIF，各行的键和值吻合。越界梭 22 返回 2。输入双表示冲突的 conflict.wif 返回 2，说明第 2 梭两种表示所分歧的综号和源行，未留下输出。然后在同一目标路径成功导出正常的外部 WIF。
- `python tests/check.py` 与 `python tests/trace_and_edges.py` 均通过。重开外部 weaveDraft 24×24 斜纹实档，四类最长浮线均为 2，阈值 2 时零条警报。套件逐格核对 576 个交点，并覆盖 sinking shed、一梭多踏盘、空系结、恒定行、接缝和已有输出保护。[weaveDraft 实例与原作者计算](https://cran.r-project.org/web/packages/weaveDraft/vignettes/weaveDraft.html) · [实际 WIF 原件](https://github.com/cran/weaveDraft/blob/master/inst/extdata/twill_2_2.wif)

纸面盲测基于实际 PDF 渲染，没有实体织机旁打印、踏盘试织或张力测量。产品说明正确限定了数字结构审计的范围。

## 修订复验与签署

在独立冻结修订 `99d9037157851a1078fb7a8f0eb3a27c105b509d` 的新私有副本 `/tmp/reviewer-workflows-p08-r2/`，对两个实际 PDF 页面分别再次栅格化并目视检查页脚。均可读到“Source file: point-sampler.wif”，显示在浮线规则和摘要的上方。`pdftotext -layout` 在两页各定位到一次完整名称。重新执行两套测试及独立的四种边界模式验证，全部通过；重新生成的五个文件仍逐字节匹配修订版发布包。非 ASCII 文件名在纸上使用 Unicode 转义，过长标签截短，完整源摘要可在 summary.json 中核对。

**最终签署：通过。** 独立复核人 `/root/review_workflows/P08-product`，2026-12-02。初审的纸单身份识别建议已在上述修订关闭。实体试织仍未进行。
