# 掩星弦册

多站掩星汇报末尾的「未见遮挡」要连同有效曝光阅读。归算者可以在同一个东、北天空切平面上重建每条阳性弦，问哪些椭圆同时满足各站计时、哪些模型会让某个阴性站在实际的一帧里检出遮挡。输出用于复核有限候选族中的可行轮廓。

## 立项与验收

- PyOTE 的读者从单站光变曲线量取接触时刻和误差。弦册接收这一步的结果。[PyOTE](https://pypi.org/project/pyote/)
- SORA 的教程从站位和星历计算切平面坐标，并按曝光剔除椭圆。弦册接收有来源的局部投影和相对速度，用教程中的独立接触坐标检验局部近似。[SORA 多站教程](https://sora.readthedocs.io/latest/guidelines/occultation.html)
- Occult 汇编观测与边缘模型。交换资料时，复核者还需看见给定候选族、每站时钟修正量和具体排除帧。[Occult 观测文件](https://occultations.org/sw/occult/FileFormat%20AsteroidObservations.htm)

两个难点分别是共享的站钟修正会让整条弦平移，读出间隙又会让一次实际穿越完全避开曝光。单弦有上下对称解。产品承诺给出正负证据、端点沿轨误差范围、可行族的离散范围和弦图。范围止于局部直线、刚体不透明椭圆和给定检测阈值。天球与地球定向转换、光变测量、全域连续反演和统计置信度由上游研究处理。

验收时从解析圆恢复两个根；给定同一条穿越，改变一个阴性站的曝窗使结论翻转；保留单弦镜像；真实教程用独立起终投影推算十个接触，报告最大偏差、阴性曝光和逐站留一结果。数值输出和示意图能在离线环境重建。

## 运行和读图

需要 Python 3.11+、NumPy、Matplotlib，可用 `python -m pip install -r requirements.txt` 安装。以下命令在项目根目录运行，已有依赖时全程离线。第二个参数是输出目录，同名产物会被更新。

```bash
python chords.py examples/mirror.json out/mirror
python chords.py examples/chariklo.json out/chariklo
python -m unittest discover -s tests -v
python tests/sora_compare.py
```

[查看解析例弦图](demo/mirror/chords.svg) · [查看 Chariklo 弦图](demo/chariklo/chords.svg) · [查看真实数据报告](demo/chariklo/report.json)

![五根阳性弦和 Hakos 离散阴性曝光](demo/chariklo/chords.svg)

镜像例中，阳性站单独允许 g=±3 km 的两个圆心。北站第 2 帧有 0.500 秒落在北侧模型内，恰好达到检测阈值。南站两次曝光之间留有空隙，南侧模型在空隙里穿越，仍然可行。[逐模型排除记录](demo/mirror/screen.tsv)

Chariklo 的 40,356 个不同模型中，1,618 个符合全部阳性接触时限。Hakos 的 400 帧排除了其中 287 个（17.74%）。余下 1,331 个，半长轴覆盖网格中的 125–175 km。去掉 Onduruquea，可行数增到 3,581，去掉 Windhoek 时一起移除该站的两台相机，可行数为 1,611。上述比例由给定网格和时限决定。外包络仍涵盖许多轮廓可能性。图中绿色短段之间的空白是曝光以外的时间；横轴向左为东。[数据来源、原始时间及坐标](examples/SOURCES.md)

## 比较两套投影

同一批正负报告，在三倍时限下用首末时刻建轨可留下 1,331 个模型，用接触点建轨可留下 1,405 个，只有 1,054 个同时通过。收紧至一倍时限，两套分别留下 6 个、4 个，共同模型仅 1 个。接触点已用于标定第二套轨迹；这部分结果衡量建轨选择的影响。各站沿轨、横轨差值和两个方向的模型差集均可追溯。[完整成员表](demo/projection/membership.tsv) · [双投影方法与误差分解](docs/evidence/V2.md)

```bash
python projection_compare.py examples/chariklo.json examples/sora-contacts.csv out/projection
```

输入 CSV 用同一事件、同一切平面、未施加站钟改正的两个接触坐标和原始计时误差，表头见样本。默认依次以一倍、三倍原始误差重算，可用 `--scales 1 2 3` 指定。每条阳性记录各有一行。阴性轨迹保持输入值。

## 复核一个可能漂移的时钟

```bash
python clock_profile.py examples/clock-lab.json examples/clock-lab-groups.json out/clock-lab
python clock_profile.py examples/chariklo.json examples/chariklo-clock-groups.json out/clock-chariklo
```

每个时钟组给出 `clock` 名、共用这一时钟的记录 `records` 和附加修正先验 `delta_s=[最小秒,最大秒]`。一个记录至多属于一组，组外记录沿用已知改正。两个接触和同组的全部曝光一起平移。组间可以各取一个允许值；若需强制相同修正，须把记录放在同组。时钟分组依据实际授时链路；留一地点统计中的 `site` 仅表示地理分组。

`clock-summary.json` 对照零附加修正、至少一个可行修正组合和所有修正组合均可行的模型数。`clock-models.jsonl` 列出通过组外固定记录的每个模型及共钟的可行分段。`allowed` 中每段为 [下限,上限,含下限,含上限]；`contacts` 列出每次接触要求的闭区间，`frames` 列出会导致单帧检出的排除闭区间及一基帧号。零修正作为固定基线单独计算，即便所给先验未包含零。

Chariklo 的三倍带首末轨迹例中，对 Windhoek C14 再扰动 ±0.25 s，会让 1,462 个模型在某个修正下可行，仅 857 个在整个扰动范围均可行。[区间推导、开闭边界与两例实测](docs/evidence/V3.md) · [整帧与零容差复验](docs/evidence/threshold-fix.md)

## 输入契约

| 字段 | 意义 |
| --- | --- |
| `event`、`epoch_utc` | 图题和统一 UTC 零点。时刻写完整日期、T 和后缀 Z；局部计算使用均匀经过秒，事件时段须避开 UTC 闰秒。 |
| `axes`、`velocity_convention` | 固定为示例中的东 f、北 g 及「站相对影」速度。位置 km，速度 km/s。传入星影相对于站的速度时须先变号。 |
| `grid.f,g,a,b,angle_deg` | 椭圆中心和半轴数组；角度自 +f 向 +g 逆时针，取 [0°,180°)。只枚举 a≥b，圆形只取第一个角度。五轴笛卡尔积最多 300,000 个元组。 |
| `stations[].id,site,kind` | 观测记录唯一 ID，site 为同一地点的分组（默认 ID）。类型为 positive 或 negative。 |
| `fg_km,relative_km_s,clock_add_s` | 该站在零点的位置和均匀的二维相对速度。原计时加已知时间修正；同一站的每一接触或每一有效帧施加同一修正。 |
| `contacts_utc,tolerance_s` | 阳性站消失、再现各自的原始 UTC 与两侧硬容差秒数，按消失、再现排序。 |
| `live_s,detect_s` | 阴性站实际可用各帧的起止秒数（相对零点，尚未修正站钟），须递增且互不重叠。仅列入质量合格的帧；缺帧、云遮和读出时间留空。任一单帧与遮挡的重叠达到阈值才排除。空数组表示没有约束。 |

变换 x(t)=p+v·t 到椭圆归一化坐标，用轨迹到原点的垂距及沿轨距离求交。正切的零时长遮挡不会贡献检测。每个阳性站同时检验消失、再现；死时间不在不同帧间累加。分站排除比例的分母均为满足全部阳性站的模型数，多站的排除集合可以重叠。

## 输出与边界

- `report.json` 保留各接触原始和修正时刻、点坐标和沿轨的早晚端点。含参数范围、分站计数和逐地留一结果，分母为零时比例为 null。
- `screen.tsv` 为每个已枚举模型输出参数、状态和各冲突站的证据，阴性项指出第几帧、修正后曝光起止和重叠秒数。可筛选 `status=allowed` 重建整个允许模型集合。
- `envelope.tsv` 每 5° 给出所有允许椭圆沿该法向的最远支撑距离，图中虚线为 72 条支撑线围成的凸外包络，包络内部可含没有可行轮廓经过的区域。无解时仅有表头。SVG 图至多抽绘 60 个轮廓，包络用全体计算。
- 收紧或扩大网格、修改时限或固定时钟修正都会改变可行范围。报告中的范围在给定网格上取极值。输入来源需另行核查；该流程不计算星历或地固坐标到天球的变换。数据充分性和非椭圆形状超出当前模型。

[核查命令、原始输出与已知误差](docs/evidence/V1.md)

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
