# Dogleg Meridian · 井轨测斜复核

拿到一张测站表，想知道两个测站之间某个深度的北移、东移和垂深，可以用这个离线 CLI。它在相邻测站之间拟合恒曲率圆弧。从任一测深 MD 查询时，结果同时给出两端原始站号、井段占比和弯曲强度 DLS。运行需要 Python 3.8+ 标准库。包内验收使用的具体版本见 evidence/v1-run.txt。

## 从一段实际井轨开始

在本目录打开终端。样例保留北海 Volve F-1 末五个连续测站。首站 MD 为 3499.9 m，北、东坐标在这一站归零，垂深沿用来源的 TVD。查询三个深度时，可混合测站和站间点。

```sh
python3 dogleg.py query examples/volve-f1.csv 3505 3580.5 3632 --frame examples/volve-frame.json
python3 dogleg.py stations examples/volve-f1.csv --frame examples/volve-frame.json -o trajectory.csv
python3 dogleg.py save examples/volve-f1.csv --frame examples/volve-frame.json -o survey.json
python3 dogleg.py query survey.json 3505 3580.5 3632 -o selection.csv
```

MD 3505 m 处在第 1–2 站之间，沿该圆弧约走过 12.56%。在 MD 3632 m，按原始表的格网北方向，本段从起点累计北移 24.97724 m、东移 −40.09432 m，TVD 为 3184.498981 m。最后两站的方向相同，末段 DLS 为 0。原始记录、单位、坐标起算方式和授权见 [样例来源](examples/SOURCES.md)。可直接查询随包的 [示例档案](evidence/field-archive.json)，或查看 [实际导出](evidence/queries.csv)。

## 用自己的资料

1. 复制 `examples/volve-f1.csv`，保留表头 `md,inc_deg,azi_deg`。每行一个站，按 MD 严格递增，允许第一站 MD 大于零，至少两站。输入为 UTF-8，可有 BOM。井斜用从铅垂向下量起的度数，范围 0–180。方位从所声明北向顺时针量取，范围 [0,360)。全部测站都要给出三列。在完全铅垂的测站，填写任一合法方位，导出结果中的该方位留空。
2. 复制 `examples/volve-frame.json`。填写 `name`、原表测深基准 `md_datum`、垂深起算基准 `vertical_datum` 和长度单位 `length_unit`（m 或 ft）。`north_reference` 取 grid、true、magnetic 或 local。填写已知资料的北向。用 `tie_north`、`tie_east`、`tie_tvd` 声明**首行测站**的三个坐标，均用同一长度单位。局部复核可显式填零并在名称与基准说明中写清。改变这三个值会平移全部坐标。
3. 将命令中的 CSV 与 frame 路径换为自己的文件。若第一份样例的最后测站改为 MD 3642，同一方向会再延续 10 m，随后可重新 `stations` 或查询 3642。用 `save` 生成供另一人重开的档案。其中包含规范化的三列原站、坐标约定、输入文件名、原始 CSV 字节的 SHA-256 和档案内容摘要。重开时先校验内容摘要，再按原始站重算。CSV 导出供电子表格查看，JSON 档案供本程序重开。
4. `-o` 会原子替换已有目标。输入文件受到覆盖保护。全批查询通过后才写结果。错误写到 stderr，输入错误返回 2，正常成功为 0；audit 有超限结果时返回 3。完整命令参数请运行 `python3 dogleg.py --help` 或 `python3 dogleg.py query --help`。

## 读表与算法

| 字段 | 含义 |
|---|---|
| kind、md | 原始测站 station 或站间点 interpolated，保留查询顺序和重复项 |
| inc_deg、azi_deg | 查询点切向的井斜、方位。严格铅垂点的方位无定义 |
| north、east、tvd | 分别向北、向东、向下为正，使用首站坐标和声明的长度单位 |
| from_station、to_station、from_md、to_md、fraction | 站号从 1 起，fraction 为当前 MD 在整段弧长内的位置。精确命中测站时归入其前一段，首站的两个编号相同 |
| dogleg_deg、dls_deg、dls_span | 整个原始区段的狗腿角、每个基准长度内的度数和基准长度。米为 30，英尺为 100。首站缺少上游区段，两项角度留空 |
| name、length_unit、north_reference、md_datum、vertical_datum | 井段名称、长度单位、方位和深度基准，随每行输出 |

对单位切向量 u、v，以 `2 atan2(|u−v|, |u+v|)` 求狗腿角 β（弧度）。在两向量张成的平面中，切向沿球面短弧匀速旋转。至任意弧长 s 的位移为 `s × sinc(θ/2) × 该小段中点的单位切向`，其中 θ=βs/段长。β=0 时直接得到直线。DLS 等于 β 的度数乘以基准长度再除以段长。两端方向距反平行不超过 1e−8 弧度时，弧平面对测量扰动十分敏感，程序报告站号并拒绝该井段。越界 MD 不做外推。

## 验收、参照与边界

运行 `./verify.sh`，它会执行独立球面中点积分原型、端到端测试以及实际档案导出重开。计算表保留双精度数字，公开资料对照的容差在 [V0 假设](evidence/V0-plan.md) 中列明。高精度位数描述数值复现能力，只有现场资料能确定测量误差。版本演进见 [进度记录](HISTORY.md)。

- WITSML 对 MD、井斜、校正后方位和 N/E 位移的语义给出交接依据。CLI 明示这些约定。读取简明 CSV，未实现 WITSML XML 或坐标参考转换。[WITSML 测站最佳实践](https://docs.energistics.org/WITSML/WITSML_TOPICS/WITSML-000-042-0-C-sv2000.html)
- wellpathpy 的 `minimum_curvature` 与 `resample(depths)` 描述从测斜表到任意 MD 的工作流。本项目逐行标出原始测站并随档保存坐标声明。未比较全套 Python API。[wellpathpy API](https://wellpathpy.readthedocs.io/en/latest/api.html)
- RESQML 给出以测站切向定义的圆弧，并讨论接近平行的数值极限。本工具只实现以 MD 作为弧长、单一长度单位、井段内恒曲率的情形。[RESQML 最小曲率样条](https://docs.energistics.org/RESQML/RESQML_TOPICS/RESQML-000-168-0-C-sv2010.html)
- welleng 提供井轨规划、测量误差和防碰功能。这里的输出用于资料几何复核，未进行误差椭球、地球曲率、磁偏角或格网收敛修正。水平轴随输入方位参照而定。以上参照来自文档或代码仓库说明，数值验证使用独立原型与公开表的对照。[welleng](https://github.com/jonnymaserati/welleng)

## 单文件交接与来源核验

`save` 会把 frame 的可选 `provenance` 原样带入档案的 `survey.frame`。随附 Volve 档案包含网页地址及表中行号、三个输入列的原列名与单位、Volve 合作伙伴署名和许可链接。自有测站请按自己的来源替换这些字段，内部表可用 `source_record` 填资料编号，缺少公开网页或许可链接时相应 URL 设为 null 并写明权属。V1 旧档案也可重开，已有档案缺失的出处须由供方补录。若同时收到原始 CSV，可核对原始字节（含换行）。摘要用于完整性检查，来源签发单位仍需另外确认。

```sh
python3 dogleg.py verify-source evidence/field-archive.json examples/volve-f1.csv
```

## 按测深审计外部控制点

拿到另一张控制点表后，先确认与轨迹使用同一坐标系、原点、北向和深度基准，再用现场规定的**三维距离上限**运行。以下将公开坐标的出版舍入误差与 0.00001 m 比较。第二条命令注入已知的东向 0.05 m 偏差，用 0.01 m 阈值筛查。

```sh
python3 dogleg.py audit evidence/field-archive.json --controls examples/controls/volve-grid.csv --control-frame examples/controls/volve-grid-frame.json --limit 0.00001 -o control-report.csv
python3 dogleg.py audit evidence/field-archive.json --controls examples/controls/volve-east-shift.csv --control-frame examples/controls/volve-grid-frame.json --limit 0.01 -o shift-report.csv
```

外部 CSV 的表头为 `control_id,md,north,east,tvd`。控制点编号须非空且唯一，可按任意顺序查询井段范围内的 MD。给这份表附上独立的 JSON 坐标约定，格式见 [控制点约定样例](examples/controls/volve-grid-frame.json)。其中 `horizontal_datum` 应说明原点及水平坐标系。它与 `length_unit`、`north_reference`、`md_datum`、`vertical_datum` 五项须与轨迹的声明完全一致。程序会逐项说明缺失或冲突。对于缺少 `horizontal_datum` 的老资料，须经来源核实后在原始 CSV 的 frame 中补录，重新保存档案后即可审计；常规查询继续支持旧档案。

报表逐点给出原始值 `control_*`、计算值 `model_*`、差值 `delta_* = control_* − model_*`、三维欧氏距离 `distance`、阈值 `limit` 和对应测站区段、MD 及区间位置。距离等于阈值时通过。全部通过返回 0，有超限仍完整导出并返回 3，输入错误返回 2 并保留原导出。在加偏差的结果中，查找 `status=exceeds` 可定位 F1-97、MD 3580.5 m、原测站 2–3。[五站审计报表](evidence/v3/control-report.csv) · [已知偏差报表](evidence/v3/east-shift-report.csv)

此处控制值与输入测站来自同一项公开资料。两者的逐轴吻合可检验变换、程序和出版精度，不能独立验证现场测量精度。生产阈值及不同坐标系间的转换需要由资料提供者另行确定。样例的可复算真北到格网北变换与许可见 [样例来源](examples/SOURCES.md)。
