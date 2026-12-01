# Segment Ring Press · 分段木碗排料单

输入每层成品内外半径与手头各块短板，输出逐层切段卡、板材收支、能逐片复尺的坐标和实际尺寸拼装样板。内孔取零可排出实心足。示例是一只自底向上由山毛榉足、枫木腹和山毛榉唇口组成的小碗。

![腹层的实际矢量样板，已栅格化供预览](evidence/belly-101.6dpi.png)

## 开始使用

Python 3.10+，运行和测试只使用标准库，无需联网。在本目录执行：

```sh
python3 -B press.py examples/copper-beech.json /tmp/segment-ring-demo
python3 -B -m unittest discover -s tests -v
```

输出路径须为空或尚未创建。第二次运行选用另一目录。示例输出为 `3 layers | 36 segments | 5 batches | 12 search nodes`。可直接打开[切段卡](examples/packet/cut-list.csv)、[板材用量](examples/packet/stock.csv)、[分批加工单](examples/packet/batches.csv)、[板边坐标](examples/packet/piece-positions.csv)及[腹层 1:1 拼样](examples/packet/layer-02-belly.svg)。图上的红虚线是车削目标圆，形块边线是粗坯拼接的位置。每层 SVG 的宽高带 mm 单位，选择实际大小／100%，预览是否裁边，大于纸幅时可用下面的 A4 拼页。打印后尺量下端两刻线中心，应为 50 mm。

## 家用打印机拼样

直接打印[四页白蜡木宽口环](examples/wide-rim-A4.pdf)，或为自己的设计导出指定层。输入仍使用同一 JSON。拼样可以在备料前打印，不要求当前库存足够。

```sh
python3 -B tiles.py examples/wide-rim.json wide-rim /tmp/wide-rim-A4.pdf
```

选择 A4、实际大小／100%，关闭适应纸张。先量每页 50 mm 标尺，再按页眉 ROW／COLUMN 将页排成矩阵；将相邻两页上对应的两枚十字重合，重叠宽 10 mm，裁去遮住下一页的纸边后贴合。单层最多 100 张 A4，超限时原始毫米 SVG 仍可供大幅面打印。[拼页预览](evidence/A4-four-sheets.png) · [可复现的像素比对](evidence/check-print.py)

## 填写自己的设计

复制[输入实例](examples/copper-beech.json)。长度字段均为毫米，库存尺寸应为已量到的可用净材尺寸。ID 与材种用最长 24 个字符的英文数字、点、下划线或短横线标记。层的数组顺序就是自底向上的顺序。

| 输入 | 含义 |
|---|---|
| `kerf_mm` | 实测锯路厚度，沿锯片法向测量 |
| 每层 `id, species, segments` | 唯一层号、指定材种、等分数 3–128 |
| `outer_radius_mm, inner_radius_mm` | 想车成的外圆和内孔半径。全层需覆盖这两圆之间的材料 |
| `height_mm, allowance_mm` | 层坯厚度、选填的单侧径向车削余量，默认 0。内孔余量到圆心为止 |
| `phase_deg` | 选填；从正右向逆时针旋转第一块的中线，默认为 0 |
| 每板 `id, species, length_mm, width_mm, thickness_mm` | 单块方端库存的唯一号、材种与长宽厚 |
| `trim_each_end_mm` | 各端不可动用的长度，默认为 0；按实情计入夹持或缺陷预留 |

## 读单与计料

设端斜角为 α = 180°/片数。成品外半径加余量是外多边形的边心距 A，内孔半径扣余量后是内多边形的顶点半径 B。故长边为 2A tan α，短边为 2B sin α，条宽为 A − B cos α。斜接角以方切为零，厚度沿碗轴方向。层间的胶合面、设计轮廓过渡和实际加工余量由制作者确定。

1. 核对切段卡上的尺寸，再按分批单中的板号、起终坐标切出矩形批料；终坐标含一道方切的锯路。在每一批料上单独定宽、定厚。允许同板不同批使用不同宽度，宽度方向余料不再用于其他批。
2. 同一批按交替方向排梯形，上下两条边分别按 `piece-positions.csv` 中起止坐标核实；两边的坐标均从原板同一端量起。跨板重新起一批。每批 m 块需 m+1 次斜切，起、末两端各有半个楔形的几何损耗，另有一道方切。以曲线或内孔剖面估算板长无法复核这些损耗。
3. 同批每件中心线长度 p=(长边+短边)/2，整批两头的楔形纵向损耗合计 d=(长边−短边)/2。所占板长为 m·p + d + (m+1)·kerf/cos α + kerf，按 0.001 mm 向上记账；可用板长以同一刻度向下取整。计量粒度服务库存核算。方切占用是该批从整个原板分离的预算。剩长列表示两端预留之外的整宽可用长度。
4. 只可用同材种且宽厚足够的板。求解器枚举每层在候选板上的整数片数，保留可行安排，无最少废料或最省切数承诺。每个层/板组合合并为一批。退出码 2 表示输入或目录错误，3 表示在该加工模型下库存无解，4 表示达到搜索上限、可行性未定；不会交付半套单据。

## 实际依据与范围

- 美国木工车削协会刊物给出 12 等分、6 英寸外径、4 英寸内径的长边、短边、板宽，以及沿板长投影的锯缝。它提供了独立尺寸基准。其整环连续条料估算与这里的分批方端毛料端损模型有不同边界。[AAW，图 2 与表 1](https://www.woodturner.org/common/Uploaded%20files/WoodFunPub/WF0305-2014.pdf#page=5)
- Des Moines Woodturners 直接提供以片数、内外径和实测锯缝估算条长的工坊计算器，说明制作者有将设计变为备料尺寸的实际流程。文中还提醒要为备用片留料。当前清单只分配输入的成品片数。[社团计算器说明](https://www.dmwoodturners.com/?page_id=90)
- Segmented Project Planner 的功能说明同时列出整环拼样、分层打印、不同备料法与胶缝错位。此工具选择交替排料及离线审计；复杂花纹、连续纹理和三维轮廓编辑仍有差距。[作者功能表](https://www.segmentedturning.com/features.htm)
- Blocklayer 的实际尺寸样板将屏幕校准、纸面打印、跨页输出分别处理。本项目用独立毫米视口和可量的标尺控制打印尺度。[公制分段样板](https://www.blocklayer.com/woodturning-segments)

上述资料直接支持切段计算、按实测锯缝备料和拼样校对的需求。把几块已编号短料都派上用场、并留下逐片库存证据，是由这些流程推断的需求。当前没有木工现场试用或实物打印记录。示例轮廓、库存、代码、图形均为本项目原创；外部资料仅链接，未分发受限制的 Excel、图片或参考工程。详见[复核记录与局限](docs/stages.md)及[验证方法](docs/checks.md)。

[独立评审、问题与复验](docs/reviews/README.md)
