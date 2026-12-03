# 岩芯取样回溯簿 · Splice Recall

当岩芯馆更换拼接版本，已经寄出的样品仍有孔、芯、节与上下界。这个离线命令行工具据此重算每个样品在两版复合深度尺度上的位置，列出实际进入拼接的厘米数，给出逐段复核凭据。航次与站点一次一个。Python 3.10+，仅用标准库。

## 五分钟复算 U1488

在本目录执行，输出目录须是新目录。

```sh
python3 -B recall.py examples/u1488/case my-report
python3 -B recall.py examples/u1488/case my-reverse --reverse
python3 -B -m unittest discover -v -s tests
```

打开 `my-report/ledger.csv`，按 `decision` 筛选 `lost`。实测层段 **U1488A-14H-3, 113–115 cm** 原来整段入选，复核版移出；样品顶部从 134.62 m 变为 135.04 m CCSF。另一支 A-28H-1, 125–127 cm 在原表选中 1 cm，新表选中 0 cm。其原表含接缝重叠，需结合 `pieces.csv` 的具体段号复核。挑选 `demo-tie-band` 可看到跨 B-2H 接缝的构造区间从 0/10 变成 5/10 cm。随附 [可核对的样品清单](evidence/demo/ledger.csv)、[分段凭据](evidence/demo/pieces.csv) 和 [输入指纹](evidence/demo/manifest.json)。

## 接自己的表

复制 [输入样例](examples/u1488/case)，替换下列表格。文件为 UTF-8 CSV，支持 BOM、引号和字段内换行。表头必须唯一。保留 leading zeros 的标识请以文本载入电子表格。

| 文件 | 必填列或字段 | 内容 |
|---|---|---|
| case.json | expedition, site, old, new, model | 前四项为文本，两个版名会写入报告；model 当前取 core_translation |
| sections.csv | hole, core, section, top_csf_m, length_cm | 每个节一行。节顶 CSF-A 深度，单位 m。节实际长度单位 cm，可留空表示未知 |
| samples.csv | sample_id, hole, core, section, top_cm, bottom_cm | 每个样品一行，节内厘米。两端相等为点样。其他标签或实测字段原值带入清单 |
| old/offsets.csv 与 new/offsets.csv | hole, core, offset_m | 两个版本分别列出每芯的累计偏移，单位 m |
| old/splice.csv 与 new/splice.csv | segment_id, hole, core, from_csf_m, to_csf_m | 每个选中段位于同一孔芯，两端均为 CSF-A 米数；段号建议保留原表行号 |

`core` 含类型（例如 2H），上下表统一；孔与站点分别登记。节顶采用馆藏实测坐标。物理深度 = 节顶 CSF-A + 节内厘米 / 100；各版 CCSF = 物理深度 + 该孔芯累计偏移。每段按原孔芯追踪。对两个版本的所有接缝投影至样品节内坐标后分段，在每段检查同孔同芯入选情况。各孔都未入选的位置标 gap；超出该版区段表总体范围标 outside。区间按左闭右开处理；点样取右侧段，整个版本最深端点由末段拥有。点样入选分数为 0 或 1，实取长度为 0。两端采用固定微米整数比较，覆盖率显示六位小数。

## 怎样读复核清单

- `old/new_top_m, bottom_m` 给出完整样品的两版坐标，含移出拼接的实体样品。位移 `shift_m` 为新值减旧值。
- `fraction` 表示样品所占的入选比例；`selected_cm` 可验算实际长度。多重入选的同一厘米仅计一次。
- `gained / lost` 表示至少一段新入选 / 移出；两类同时出现记 `redistributed`，即便两版比例恰好相等。入选部分相同且有位移记 `moved`，其余记 `same`。缺少节顶或某版偏移记 `unresolved`，对应数值留空；检查 `review_flags`。
- `pieces.csv` 中 `other_core` 表示该深度有另一个孔芯入选。`overlap_selected / overlap_other` 保留所有重叠的段号。用段号追到原表，结合 `manifest.json` 的版本名与 SHA-256 记录引用。
- 输入坐标反向、超出已知节长、重复标识、表结构不合等使整次运行以状态码 2 结束。输入文件保持原样，成功时写入完整的新报告目录。

## 资料、取舍与适用范围

Drury 等以高分辨率 XRF 与照片修订 U1488 的拼接，报告单芯偏移差可达 0.84 m。选址的实际依据是这次发表过的修订；“馆员需要批量回溯”属于产品推断，尚无馆藏用户试用。[U1488 修订报告](https://doi.org/10.14379/iodp.proc.363.205.2021)

| 已查参照 | 提供的能力 | 本工具与它的接口或范围 |
|---|---|---|
| Expedition 398 方法第 3 节 | Correlator 产生拼接和偏移表，CSF-A 允许芯间重叠 | 使用两种输入，按芯身份判断已采样品是否实际入选。[方法章节](https://publications.iodp.org/proceedings/398/102/398_102.html) |
| SPLAT 指南第 13–15 页 | 在管理员选定的 splice 上安排新样品系列，并设定延伸重叠 | 输入已取样品，比较两版所属区间，输出追踪记录。[SPLAT 指南](https://iodp.tamu.edu/SPLAT/assets/SPLATQuickStartGuide.pdf#page=14) |
| U1331–U1334 修订结果 | 分别发布 tie points、revised composite depths 和 mapping pairs | 当前支持按芯平移；更细的非线性 mapping pairs 需要独立变换模型。[研究材料与表目录](https://publications.iodp.org/proceedings/320_321/201/201_3.htm) |

单个样品须落在一节内，跨节馆藏组合件请由馆员按实际节界拆行并保留共同标识。输入沿用哪版节顶或 rounding 按来源确定。某些原表独立四舍五入后，在投影后会出现厘米级重叠或缺口；本工具保留该差异供人工判断。伸缩校正、同层推断、申请取样与地质定年超出此模型。只有孤立 CCSF 数字时需先补孔芯节和节内位置。版本区段表要覆盖研究范围；截取版的 outside 无法代替完整站点结论。

## 复现与许可

示例包含五张有出处的原始表及离线重建脚本。107 条已发表实测行归到 101 个唯一层段，同一地址上的测值按原行号分别保留；这些地址无法确认对应了多少独立容器。另有 2 支明确标记的构造样品。节顶从发表的样品顶部减去节内偏移获得，原表没有实际节长，示例将其留空。详见 [来源、转换与许可](examples/u1488/SOURCES.md)。原创代码、文档和构造样品采用 [MIT](LICENSE)。[版本记录](ITERATIONS.md)。

## 重开旧报告，核查一件实物

运行 `python3 -B recall.py examples/u1488/case evidence/demo --check` 会在临时目录从原始输入重算、核对归档清单和两张表的全部字节。输入来源、版本顺序、样品结果或逐段文件不同，命令将指出第一个不匹配文件并以 2 退出；原件只读。反向报告核对时也带上 `--reverse`。加 `--sample U1488A-14H-3-113-115` 能提取已核对的样品与所有分段，见[一次实际重开](evidence/v3-sample.json)。[独立问题与复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P05/workflow/)

## 本次交付的复验依据

用 U1488 的 101 个已发表采样地址和 2 个构造样品重算两版，追到两条失去拼接归属的实际地址。 受验版本 `5241b63a0ecf`。[workflow 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P05/workflow/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
