# 站内通路 · Station Thread

在波士顿 Aquarium 站，假设临水入口的 925 号电梯停运，哪条通路消失？用随附的 2025 年 6 月历史数据，可以沿着站方记录的每一段通道，从入口走到站台，再查看停梯后在哪里走不通。适合交通数据编辑检查站内连通性和无台阶路线。

## 试一次停梯

Python 3.10+，只用标准库。实际验证版本为 3.12.14。在本目录运行：

```sh
python station.py data/aquarium place-aqucl --inventory
python station.py data/aquarium place-aqucl --close-facility 925
python station.py data/aquarium place-aqucl --close-facility 925 --pair door-aqucl-atlanticelev 70043
python station.py data/junction J --close-facility L1 --pair E A
python station.py data/junction J --close-facility L1 --close-facility L2 --json > closure.json
python -B -m unittest -v
```

Aquarium 的 4 个入口、2 个站台组成 16 个有方向的组合。`925` 对应 `aqucl-000`、`aqucl-001` 两条单向记录。假设同时关闭后，原先有条件连通的 4 个无台阶组合失去通路，分别是临水电梯入口与两个站台的进、出方向。State St (South) 与两个站台之间的通路仍在。只关闭 `aqucl-001` 会留下反向记录，丢失的组合只有两个。此结果对应所附历史调查和该次假设。[完整矩阵](evidence/aquarium-matrix.txt) · [单条路线及截断边](evidence/aquarium-route.txt) · [数据许可和原始归档](data/ATTRIBUTION.md)

去往 `70043` 的停梯前见证依次经过 `aqucl-001 → 111 → 100 → 088 → 004 → 035`（后五项省略共同前缀）。其中两段电梯共报告 120 秒，其余四段缺少用时。关闭后只到得了入口本身，唯一向外的 `aqucl-001` 已关闭。历史数据缺少宽度字段，因此这条无台阶路线的状态是 `conditional`。

## 用自己的数据

把第一个参数换成包含 `stops.txt` 的目录，或根层含这些表的 GTFS ZIP。第二个参数是 `location_type=1` 的车站 ID。用 `--inventory` 获取该站的入口、站台、登车区、电梯边与设备编号。`--close ID` 可重复，逐条关闭 pathway。`--close-facility ID` 依据可选的 `facility_id` 扩展关闭该站内所有匹配记录。原始 GTFS 没有全网统一的电梯设备 ID。如无映射，请逐条指定方向。`--pair FROM TO` 展开一个有效的入口/站台对；`--json` 输出完整证据，便于重开、筛选和对比。

| 结果 | 在本次审计中的含义 |
|---|---|
| `modeled` | 找到有方向的见证，所检查条件均成立。`unrestricted` 只检查方向与关闭记录。 |
| `conditional` | 图中有无台阶见证，至少一条边宽度未知、端点无无障碍标注，或需假设移动步道可用。 |
| `no_route` | 在所检查的有向站内图和配置下，不能从起点走到终点。输出可达节点及受阻边界。 |
| `unknown` | 缺少通路调查、端点没有边、路线可能经过未纳入的其他站点，或站台可从外部道路直接进入。 |

`step_free` 排除楼梯、扶梯、有非零台阶数的边及明确标记不可达的站台或入口。默认宽度下限 0.80 米，已报告坡度绝对值上限 0.083，可用 `--min-width`、`--max-slope` 修改。两者是编辑比较参数。规范将空白 `max_slope` 视作无坡度；宽度空白保留条件。移动步道须用 `--allow-moving` 纳入，仍附上条件。子站台和入口按父级继承 `wheelchair_boarding`。原始路段时长只用于展示，有双向记录时反向沿用同一个值。计算优先选择条件边最少的路线，再选择段数最少的路线，等价时按固定 ID 顺序选一个见证。

同一站内平台下如有登车区，矩阵保留每个登车区的入口组合，同级关系本身不会生成“瞬移”边。直接连入本站的邻站入口可成为共享入口，其余跨站边单列在 `excluded_boundary_paths`。没有站内路径或入口的车站可能缺调查。轮椅与车辆衔接、门是否实际开放、实时设备状态、绕行街道都需要其他数据。

JSON 自带输入表 SHA-256、原始 stop/pathway/level ID、宽度/坡度、标牌、设备和双向信息。每个方向均有前后两种策略的有序边见证。`blocked_frontier` 指向从可达集合往外但被过滤的边；`incoming_only` 保留反向才会跨出集合的单向记录。`lost` 指曾有见证的组合在指定场景失去见证。`rerouted` 表示仍连通但见证改变，`downgraded` 表示剩余路线需要新的条件。删除边的实验中 `gained` 和 `upgraded` 应为空。

## 迭代与验证

- **V0** 对并行电梯、单向闸门和楼梯作独立探针，第二台电梯接替第一台，两台全关时仍可走楼梯。`python evidence/probe.py`。[实际输出](evidence/v0.txt)
- **V1** 接入有向 GTFS 多重图、设备停用、模型约束、层级、时间和见证。针对自制七条边穷举全部 128 种停用子集，以独立的关系闭包复核每条返回见证。测试还覆盖丢失数据、跨站边、实站单向与整台停用、JSON 重开和输入错误。八项测试通过。[测试输出](evidence/test-log.txt) · [错误退出](evidence/rejected.txt) · [可重开的示例结果](evidence/junction.json)
- **V2** 独立评审从原始归档重建站内图，用单独编写的 BFS 逐项核对 256 个方向与场景组合。复现的导入缺陷是非法 `stop_access=9` 被解读为 false。现按 GTFS 规范检查合法枚举、父站和位置类型。空白字段在 JSON 中保留为 null。[独立报告](reviews/independent.md)
- **V3** 用 `python station.py data/aquarium place-aqucl --facility-cuts 2` 检索最小设备停用组合。Aquarium 数据有 12 个具名设备，单台和两台合计 78 个场景。临水电梯入口至 70043 的通路除受单台 925 影响，也会在 913 与 923、914 与 923、923 与 924 同时停用时消失。小型 Junction 实例验证了两部并联电梯同时停用才会切断同一通路。[Aquarium 全结果](evidence/aquarium-cuts.json)
  
组内每条 pathway 均随设备停用，“最小”指其中任意真子集都不足以消除该方向的无台阶图见证。枚举上限由参数给出，可取 1 至 3。设备枚举只考虑有编号的映射，缺设备编号的路段保持原样。基线状态逐行保留，未曾找到见证的方向不会计入故障组合。策略约束与 `--pair` 可同时使用，`--json` 保存设备到边的映射与来源表摘要。

项目 `20261201-heliograph-4e0021-P06`，独立负责人 `/root/transit`。[设计、需求实证与验收标准](charter.md)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
