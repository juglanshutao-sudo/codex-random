# 路口转向证词 · Turn Relation Book

给 OSM 校对者的离线 CLI。输入一个小片区的 OSM XML 快照和路口节点 ID，输出有向入口 × 出口的逐行表。每行保留两侧相邻节点、道路 ID 和决定这条转移的关系 ID。英国 Guildford 样本中，沿 York Road 的 way 4418767 从节点 834034007 驶入 270186，再沿 Stoke Road 的 way 4641665 驶向 13343390600，关系 113421 将它标作禁转。[真实输出](evidence/york-stoke.csv)

## 运行

在本目录使用 Python 3.10 或更新版本，仅依赖标准库。联网仅用于自行更新样本。查看全部转移、保存给同事的 CSV 与诊断、生成含街名及诊断的 JSON，可以分别运行以下命令。

```sh
python turnbook.py examples/york-stoke.osm 270186
python turnbook.py examples/three-arms.osm 1 --format csv > turns.csv 2> diagnostics.txt
python turnbook.py examples/pender-granville.osm 278079897 --format json > review.json
python turnbook.py examples/pender-granville.osm 278079897 --relation 7784241
python -B -m unittest -v
```

对于自己的路口，将文件和节点 ID 换成对应输入。XML 应含该路口、所有接入道路的相邻节点及限制关系；省略整条道路或关系时，本工具无法从切片内推断其存在。输入错误退出 2，完成审计退出 0，数据问题写入审计结果。文字和 JSON 包含诊断，CSV 将诊断写到标准错误。默认按道路和相邻节点数值排序。

## 阅读转移证据

`from_node` → `via` 是进入方向，`via` → `to_node` 是离开方向。道路 ID 相同且相邻节点相同才标作 `reverse_same_edge=True`。普通 no 关系排除目标出口。only 关系在目标出口的 `requires` 列出现，在同入口其余出口的 `excludes` 列出现。多个 ID 用空格分隔。

| status | 本文件内已求值的关系给出的证据 |
|---|---|
| unopposed | 没有关系支持强制或排除这对边 |
| required | 有 only 明确指向该出口 |
| prohibited | 一条或多条关系排除该出口 |
| conflict | 同一出口同时收到强制和排除证据，需核对原始关系 |

[手绘三岔口](examples/three-arms.osm) 中，10 只能转入 20；30 禁止沿原边掉头。以 10、20、30 为行列次序，预期表如下。损坏关系 102 指向缺失道路 99，需回原始数据补查。[实际 CLI 输出](evidence/three-arms.txt)

| 从＼至 | 10 | 20 | 30 |
|---|---|---|---|
| 10 | 禁止 100 | 强制 100 | 禁止 100 |
| 20 | 无已知限制 | 无已知限制 | 无已知限制 |
| 30 | 无已知限制 | 无已知限制 | 禁止 101 |

## 追查单条关系

`--relation ID` 显示原始关系标签和成员的相邻节点。每条 from/to 路段分别列出物理相邻节点与能沿指定方向通行的节点。若私有通行权或单向规则排除了该路段，两个集合可以不同。过滤后的表只保留这条关系明确支持或排除的行，同时保留那些行上相反的证据。JSON 的 incoming/outgoing 和 applied_relations 描述整个路口，rows、relation_detail 和 diagnostics 对应选中关系；CSV 模式会把解释、诊断写入标准错误。

温哥华的关系 7784241 免除公交类车辆。对本工具设定的普通私人小客车，该关系禁止沿 West Pender Street 原边折返。关系 6930540 的起点道路可驶入，其目标 Granville Street 标为私人通行，报告保留该出口真实邻点和排除原因。[折返证据](evidence/v3-relation-7784241.txt) · [私人出口证据](evidence/v3-private-exit.txt)

## 判定范围

- 对普通机动车，采用代码中列出的常见机动车道路类型及固定 oneway。显式反向、机动车专属单向、环岛和 motorway 的隐含单向都参与建边。通行许可按 motorcar、motor_vehicle、vehicle、access 的次序读取；私有道路和带所识别条件访问的道路单列。
- `except=motorcar`、`motor_vehicle` 或 `vehicle` 会免除本画像。仅列出 psv、bus、taxi、bicycle、foot、hgv、motorcycle、tram 中一个或多个时，规则继续适用于私人小客车。空白值与未知类别保留诊断。此工具不计算条件的起止时间，出现车型或时间限制的复合关系仍交人工复核。
- 普通的 no/only 左、右、直行、掉头共八个值可求值。角色必须是单一 from/to 道路与唯一 via 节点，两条路都明确终止于此。若进出使用同一条路，报告显式区分原边返回；不同道路间的急弯也可按 relation 所标记的方向求值。
- 车型专用、未识别的 except、条件限制、多 via、via-way、no_entry/no_exit、内部或重复端点均留作人工复查。一个缺少 via 的关系若接触本路口道路，可作为候选诊断出现。未知 oneway、缺少相邻节点、无法按照单向驶入或驶出的关系会留下 ID。
- 结果描述局部切片内所选规则的证据。车道适用规则、途经资格、辖区默认规则、节点障碍、标牌真实状态和几何角度尚未求值。`unopposed` 不能作为导航或合法通行结论。全文件在内存中解析，范围限于街区级 XML 快照。

## 样本、需求与阶段记录

- V0 核查真实关系是否能连接到实际路口端点。英国样本两个关系共四个角色全部吻合。[探针](evidence/v0_probe.py) · [输出](evidence/v0.txt)
- V1 已建立从 XML 到方向边、关系冲突矩阵、连续可读表、CSV 与 JSON 的流程。英国样本 16 对转移，2 对有禁转证据。温哥华样本中两条私有道路被排除，九条附公交例外关系保留诊断；余下四对边均无已求值的限制。对照该结果可看到删减范围对结论的影响。[温哥华报告](evidence/pender-granville.json) · [12 项边界与 CLI 测试](evidence/v1-tests.txt)
- OSM Inspector 的断链排查、JOSM 的角色/方向诊断、osmium 的引用检查是三项对照。实现复现了所选子集在单个路口的核查与回溯，没有提供全区域概览、图形化编辑或大文件流式检查。2026 年 9 月温哥华编辑者描述过同一入口多个 only 难以解读的情形，已纳入矛盾测试。项目定位与需求、资料链接见[立项记录](registration.md)。
- V2 修复自行车专用的单向时段标签导致机动车入口消失的问题。原先三岔口只剩 4 行，修复后恢复 9 行，两条关系均保留。机动车专属和一般单向条件的对照仍各为 4 行。[修正前](evidence/v1-scope-before.txt) · [修正后](evidence/v2-scope-after.txt) · [独立评审](docs/review.md)
- V3 增加关系级别的逐方向检查以及私人小客车例外核算。在同一温哥华快照上，现在能定位两条适用的禁止掉头关系 7003929、7784241；其余两行维持 unopposed。涉及私有道路的另九条限制留有方向诊断。17 项测试均已通过。[当前完整报告](evidence/pender-granville-v3.json) · [测试](evidence/v3-tests.txt) · [修改与限制](docs/revisions.md)
- 样本下载和脱敏投影使用 OSM API、curl 与 Python ElementTree。真实数据 © OpenStreetMap contributors，使用 ODbL 1.0。[来源、许可及快照校验](examples/SOURCES.md)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
