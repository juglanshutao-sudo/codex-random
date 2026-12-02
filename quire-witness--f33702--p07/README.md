# Quire Witness · 册帖实物核对

用一份带出处的 JSON 观察记录，编出叶位编号表、共轭双叶展纸表、当前对开表及逐帖 A4 结构图。按叶码反查时，可以查明一张替叶和同一位置的旧纸残根各与哪一叶相连。程序仅显示编目员录入的共轭或假说。全程离线，Python 3.10+，仅标准库。

```sh
python3 -B quire.py show examples/cabinet.json
python3 -B quire.py locate examples/cabinet.json --folio 22b
python3 -B quire.py locate examples/cabinet.json --quire A --material 5.original
python3 -B quire.py export examples/cabinet.json /tmp/quire-cabinet-packet
python3 -B -m unittest discover -s tests -v
```

导出目录必须尚未存在，父目录必须已存在。输入错误返回 2；查询无匹配返回 1，并输出空 hits。单次叶码查询返回全册的所有精确匹配，可用 `--quire` 限定。记录一份新册时，先复制并修改样本，再运行上述命令。[录入规则与术语](docs/field-guide.md)

## 柜台练习

1. 输入 `cabinet.json` 的第 5 位收一张题为 22b 的现代单叶。其前身仅留残根。用上述两条反查，现叶没有关系，原材料通过 R2 与位 2 相连。核对时指向记录中引用的实验观察 bench。
2. 看图，下方关系表中的 R3 为待查的 3–4，图中画虚线。CSV 的 sheets 表将其保留为 proposed。先排除不确定边再统计已证实的双叶。图上省略的长名称可在旁附的 CSV 中读全。[A4 样张](evidence/cabinet/q001-01.svg) · [展纸表](evidence/cabinet/sheets.csv)
3. 试用真实馆藏的第 11 帖。执行 `python3 -B quire.py locate examples/jesus-qd2.json --folio 72`。全帖四个位置，f.71 后有缺位，f.72 占第 3 位。馆目未交代每对纸的关系，样本未补入任何配对。[馆藏事实与许可说明](docs/sources.md)

4. 查找只有馆目编号的缺叶。执行 `python3 -B quire.py locate examples/nn241.json --absent-folio 509`，得到 Cambridge MS Nn.2.41 第 53 帖的缺位 7。同号用 `--folio` 查询返回空，现存对开仍是 508v 与 510r。纸上用 † 标记这类号码。[馆目样张](evidence/nn241/q001-01.svg) · [已保存的反查结果](evidence/nn241-lookup.json)

## 输出交付

- `materials.csv` 每件材料一行，叶位从 1 起、册帖各自编号。遗失位不使用现代叶码。
- `sheets.csv` 每条显式关系对应一次展纸，两面分别标为先后材料的 recto/verso。缺替材料上的面号用于定位历史位置。裁掉的纸面没有现存图像。
- `openings.csv` 现叶相邻两面的检视顺序。中间缺位另列；表只覆盖每个已录帖内部，适合处理仅摘录若干帖的记录。
- `sources.csv` 和 `record.json` 分别给出本次图表的引用编号和完整分析结果。`qNNN-PP.svg` 逐帖分页，打印纸型 A4 纵向，缩放 100%。大帖以箭头标出跨页配对。导出包中的 input.json 保留全部输入字段，可直接重新查询、修改或另行导出。

## 需求与边界

VisColl 记载宾夕法尼亚大学的实际编目流程，由模型同时生成公式和馆藏图；Cambridge 的实例给出缺叶位置和现存叶码；TEI 的教学例将残根和旧对叶写在同段说明。由这些事实推测，离线批量追溯“哪条纸、哪个位置、什么来源”能帮助二次校核。目前没有直接访谈或工时测量。实物鉴定、装订影像配准及完整 VisColl 导入属于后续馆藏项目的工作。[来源、具体参照与差距](docs/sources.md) · [运行证据与阶段记录](docs/stages.md)

[独立评审、问题与复验](docs/reviews/README.md)
