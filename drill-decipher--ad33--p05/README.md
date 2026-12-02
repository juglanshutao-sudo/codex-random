# 旧钻带定标

把旧 Excellon 文件与独立尺寸记录放在一起核对。输入包含可接受的单位、定点位数和补零端，工具逐一解码圆孔，把每种解释与定位孔中心距或整组孔的中心跨度相比较。两个计量口径都成立时，输出会保留两套坐标供设计方核实。

![两只橙色定位孔来自钻带第 7 和 8 行，蓝绿色孔来自第 9 行](evidence/measured/preview.png)

## 运行

需要 Python 3.10 或更高版本，只用标准库。以下命令从本项目根目录运行，输出路径应尚未存在。

```sh
python3 -B decipher.py examples/legacy.drl examples/measured.json --out result
python3 -B -m unittest discover -s tests -v
python3 -B experiments/v0.py
```

打开 `result/report.json` 看结论；`survivors` 是所有相容几何组。查 `result/candidates.csv` 可以把格式、单位、补零端与各组对应；每个可解码组有一份毫米孔心 CSV 和一张静态 SVG，包含已被尺寸排除的组。文件名如 `G001` 表示发现顺序，没有可信度排名。绘图以同一缩放比例表示两轴和孔径。相近或重叠的孔可用 CSV 定位。

## 带入自己的参照

复制 [示例配置](examples/measured.json)。把连接器中心距、检具记录或机械图的尺寸填入 `mm`，把双侧绝对公差填入 `tolerance_mm`，把记录编号、版次、测量口径填入 `source`。距离约束的 `lines` 使用**原文件物理行号，从 1 起算，空白和注释也占一行**。尺寸使用毫米的非负十进制数，建议加引号，含等号的公差边界计为相容。多个参照须同时成立。

| 字段 | 可填值与含义 |
| --- | --- |
| `units` | `mm`、`inch`。1 inch 固定换算为 25.4 mm。 |
| `formats` | 如 `[[2,3],[2,4]]`。每项为整数位和小数位，支持整数位 1–9、小数位 0–9。 |
| `pads` | `left` 向左补零，`right` 向右补零，`none` 要求齐宽。负号单独处理。 |
| `header_zero_means` | 缺省 `retained`，把 LZ/TZ 当作**保留**哪一端。此时 LZ 向右补、TZ 向左补。若供应商约定标签指**省略**的一端，可指定 `omitted`，结果中会记录。 |
| `references[].kind` | `distance` 使用两行孔心的欧氏距离；`span_x`、`span_y` 使用全部孔心的最大坐标减最小坐标，省略 `lines`。板框宽度或孔外缘尺寸须先换算为同一孔心口径。 |
| `references` | 空数组表示没有独立参照，仍导出全部可行候选。 |

候选来自三个列表的笛卡尔积，完全重复的规格只计算一次。显式小数始终按字面读取；混合写法仅对无小数点的字段补零。支持 `INCH`、`METRIC`、`M71/M72`、单位头内的 `00.000` 模板、`;FILE_FORMAT=2:3`、示例中的 KiCad `;FORMAT=` 声明。所有已识别声明附原行号保留。对仅含显式小数的坐标，定点位数与补零端不影响数值。几何按原文件行、工具号、毫米孔心和孔径全等归组，配置中的每个候选仍保留独立行。

## 验收样本

| 输入和配置 | 实际结果 | 可复核输出 |
| --- | --- | --- |
| legacy + measured | 第 7、8 行，2.3 左补得到 1 mm，2.4 得到 0.1 mm。1.00 ± 0.02 mm 只容许 G001。第 9 行只写 Y，沿用前孔的 X=2 mm。 | [逐项测量](evidence/measured/report.json)、[孔心表](evidence/measured/G001-holes.csv) |
| legacy + no-reference | `unverified`，保留两套几何 | [比较表](evidence/no-reference/candidates.csv) |
| legacy + wide-tolerance | `ambiguous`，0.55 ± 0.45 mm 的两个端点同时通过 | [两组结果](evidence/ambiguous/report.json) |
| legacy + disagreement | `inconsistent`，两种 Y 向孔心跨度分别为 2、0.2 mm，与 4.00 ± 0.01 mm 均不符 | [排除理由](evidence/disagreement/candidates.csv) |
| pcbnew-inch + pcbnew-inch | KiCad 公布的两孔显式英寸坐标中心距为 88.9 mm。4 种英寸候选产生相同几何，4 种毫米候选均被文件头排除。此例检查公开格式与换算。 | [声明和候选来源](evidence/pcbnew-inch/report.json) |
| unsupported + measured | 第 7 行 G91 触发 `input_error`；停止解析整份文件，返回 2 | [诊断](evidence/unsupported/report.json) |

所有比较完成时退出码为 0，业务结论以 JSON 的 `status` 为准。一个相容组且有参照给出 `unique_geometry`，它只描述本次配置中的候选。输入错误返回 2。格式或量距约束排除所有候选时也会生成比较表。

## 支持范围与依据

支持绝对模式圆孔、选刀、显式孔径、后继行省略单轴、常见头尾标记。首孔须给齐两轴、选用已定义的正孔径工具；文件应使用固定单位，未知有效指令一律附行号报错。增量、槽孔、路径、重复阵列、机床控制及外部刀表均超出核算范围。定点输入每侧最多 18 位；`Decimal` 用 96 位精度解码和计算，对欧氏距离以距离平方比较公差，报表中的无理数以十进制近似显示。工具无法从候选之外的方言找回实际比例，独立尺寸越少，越容易保留多套释义。

- Ucamco 解释了早期 NC 文件的隐含小数点问题，并把 XNC 作为明确的交换子集。立项引用的文件 305 题页为 2019.02.16；2021 年 12 月 6 日公告给出的修订文档为 452。[原 PDF](https://www.ucamco.com/files/downloads/file_en/305/xnc-format-specification_en.pdf) · [公告](https://www.ucamco.com/en/news/xnc-format-specification-revision-202111) · [2021.11 规范](https://www.ucamco.com/files/downloads/file_en/452/xnc-format-specification-revision-2021-11_en.pdf)
- LinkCAD 导入说明列出单位、数字位数、零省略及文件优先级。默认的 retained 口径与其 TZ/LZ 对照表相符。LinkCAD 还能导入布线路径并覆盖错误文件头；本工具只检验文件声明容许的圆孔解释。[Excellon 导入说明](https://docs.linkcad.com/formats/excellon/)
- KiCad GerbView 读取器源文件注释第 22–46 行给出实际 Pcbnew 显式英寸输出。[测试输入](examples/pcbnew-inch.drl) 取原样本首两组数值并用精简指令重新组织，保留负 Y、选刀和单位声明；两孔距离仅用作回归，模拟检具记录另见 legacy 算例。GerbView 支持的命令和机床变种更多。[KiCad 源文件与样本](https://docs.kicad.org/doxygen/excellon__read__drill__file_8cpp_source.html)
- Gerbv 可在同一查看器检查 Gerber 层与钻孔层。这里的 SVG 分别呈现各坐标组，供无查看器时检查孔心及其原行号；铜层套合仍需 CAM 工具。[Gerbv](https://gerbv.github.io/)

## 交付与许可

命令入口 [decipher.py](decipher.py)，标准库测试 [test_decipher.py](tests/test_decipher.py)，实验记录 [ITERATIONS.md](ITERATIONS.md)，演示和原始结果见 `examples/`、`evidence/`。生产运行与测试均可离线完成。预览 PNG 由 Inkscape 从 SVG 渲染，仅重制该 PNG 时需要 Inkscape。原创代码、数据配置与图形采用 [MIT 许可证](LICENSE)；外链文档、商标及 KiCad 源文件保留各自权利，本仓库未分发这些源文档。
