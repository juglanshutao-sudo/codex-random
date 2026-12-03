# 井口基点修订簿

水文记录员收到复测签单后，可用旧台账和批准的新台账重算历次人工测尺水位，核对哪些已发布批次需要调查。每个结果保留原始读数、两版有效条目、原始基准、修订来源及比较所用的基准转换。适合本地批处理或在档案移交时复跑。

## 重放示例

需要 Python 3.9+，仅用标准库。输出目录须为新路径。以下命令在项目根目录运行。

```sh
sh demo.sh /tmp/well-audit-demo
python3 -B -m unittest discover -s tests -v
```

在 `affected.csv` 中查 O01。六月最后一秒的尺读数为 5 m，地面标高 100 m，井口的旧高度为 0.4 m，更正为 0.5 m。水面标高由 95.4 变为 95.5 m，差 +0.1 m，批次 2024-Q2。O02 是同一测点在午夜生效的新台账条目，其差为零。O03 是同井另一测点的水面高于测点读数。其修正留到 2025-02-01 才启用，O03 在 `prospective.csv` 中留有后续条目 A4。O06 缺测点，进入 `review.csv`。原始演示留在 [evidence/v1/demo](evidence/v1/demo)。

```sh
python3 well_datum.py --readings examples/readings.csv \
  --published examples/published.csv --revised examples/revised.csv \
  --out /tmp/well-audit-no-tie
```

这次 O05 的旧 71.1 m 和新 72.7 m 属于不同垂直基准，差值留空。演示命令另外提供 `--transforms examples/transforms.csv`，该井的签认转换将旧标高加 1.50 m 后再比较，差为 +0.10 m。

## 输入约定

文件采用 UTF-8 CSV，支持 BOM，表头见 [examples](examples)。表头集合必须完整，列可换序。每张表的首要标识须非空且唯一。时间为含时区的 ISO 8601 秒级时间戳，可带至多六位小数，统一到 UTC 比较。所有区间左闭右开，空结束时间表示仍有效。

| 表 | 字段及业务含义 |
|---|---|
| readings | observation 为读数编号，well 与 point 为物理井和测点，measured 为测量时刻。reading 为非负幅值，direction 取 down 或 up。release 可空，source 指向现场簿或处理完毕的读数凭据。 |
| published、revised | 两个完整版本各自独立。entry 为本版条目标识，start/end 为批准适用区间，recorded 为登记时刻。policy 取 baseline、correction 或 prospective。datum 是明确的垂直参照标识，lsd 是地面标高，offset 是测点相对地面的带符号高度，共用 unit。source 指向签认记录。 |
| transforms，可选 | entry、well、from_datum、to_datum、start、end、shift_m、source。仅按列出的井、方向和生效时间使用。换算为新基准时给旧标高加 shift_m。由提交者确认转换适用于该井或测点，包含签单编号。 |

单位仅支持 m、cm、国际英尺 ft（精确值 0.3048 m）。输入普通十进制数，整数部分最多 12 位、小数部分最多 9 位。直井内已校正的垂直距离为正向下，水面高于测点用 up 和非负幅值。负的 offset 表示测点低于地面。水面地面下深度等于带方向尺读数减 offset。绝对水位标高等于 lsd 减地面下深度。输出全部为米，按精确十进制计算，保留所算数位，现场仪器精度另行判断。

`prospective` 使用签认的起用时刻 start。台账维护者应将先前有效的历史条目保留到此边界。该条目之外的测量仍匹配其当时有效的旧区间。记录时间只用于追踪登记，允许事后入库。重叠条目、空档、未知日期、缺少单位和无批准转换均可使记录转入复核。条目日期无法解析时，该井和测点的选取保持待审。同一时间可以有多个测点，缺 point 时须查原簿。

## 交付与判断

| 文件 | 读法 |
|---|---|
| audit.csv | 每次读数一行，按原始顺序。old/new 是各自原基准下的结果。old_in_new_datum_m 是可比较的旧量。 |
| affected.csv | delta_m 非零的记录，附 release。逐行数学变化用于圈定工作范围，重签由机构按精度、审批和业务阈值决定。 |
| review.csv | 无法确定的记录，reason 标出重叠条目、缺测点或转换等。可确定一侧时仍输出原生标高。 |
| prospective.csv | 匹配到未来生效的 prospective 签单的较早读数，附最近一次后续签单。 |
| summary.json | 三种结论的条数、输入文件各自的 SHA-256，供复跑时核对档案。 |

出现逐行待审也会完整交付，退出码为 0。文件结构或重复编号错误则退出 2。旧输出目录受到保护。该工具面向竖直人工测量，不处理斜井的尺路几何、压力换算、传感器补偿、实时流、不确定度推算或自动发布。签单与基准转换的专业批准由资料提供者完成。

## 需求、参照与材料

- USGS GWPD 3 说明多测点井须区分各测点，且更换时要记录日期和相对地面位置。图 1A/B 的 5.5−1.5=4.0 ft 和 5.2−(−1.2)=6.4 ft 可独立验证符号。示例 F1A/F1B 采用图中数值，100 ft 本地标高与时刻是自设的测试值。[USGS GWPD 3，第 20 页图 1](https://pubs.usgs.gov/tm/1a1/pdf/GWPD3.pdf#page=2)
- Victoria WMIS 说明测点与已知标高点不同时，需要应用两点偏移再减测深。这里保留两版偏移和地面下深度，可逐笔检查等式。[WMIS 计算说明](https://data.water.vic.gov.au/calculating-groundwater-level-and-elevation)
- GroundWaterML 2.2.1 §11.5 要求给井标高指定垂直参照。CSV 中追踪每版 datum 的目的相同，本工具不提供 GML 模式验证或 XML 导出。[OGC，要求 56–57](https://docs.ogc.org/is/19-013/19-013.html)
- USGS 对错误测点记录、精度提高和未知时刻发生沉降分别给出修订情景，并有机构阈值和审批程序。产品推断是签发人员需要在人工审批前获取受影响的观测和批次。样例用签认生效日示范未知起始的沉降，对其他情况依输入签单确定适用期。[USGS 地下水记录修订指南](https://water.usgs.gov/osw/RevisionsGuidance.html)

源码、文档、原创合成案例依 [MIT 许可](LICENSE) 发布。仅在 F1A/F1B 使用公开技术报告的数值事实，所列标准与指引的原文、图片与现场私人数据均未随包分发。演示中的井、签单、批次和转换不对应实际监测结果。

## 按发布批次交接

在生成目录打开 `releases.csv`。每个发布批次按井及新版垂直基准分组，列出需修订与待查的原始观测编号、尚有将来签单的观测数，以及已能比较的最大绝对修订幅度。当前不可比较时该数值留空；无批次标识也原样留存。同一生效时刻有多份将来签单时，`prospective_state=multiple`，可回读明细上的编号及修订账。对照[有签认基准转换](evidence/v3/with-tie/releases.csv)与[撤去转换](evidence/v3/no-tie-releases.csv)时 2024-Q4 的结果。[独立审查](../_lab/batches/20261202-7ab3684e07cb/reviews/P08/workflow/)

## 本次交付的复验依据

两条公开测尺图重算为 1.2192 m、1.95072 m；撤回基准转换后留存原高程并把对应发布批次移入复核。 受验版本 `362faa6a740d`。[workflow 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P08/workflow/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
