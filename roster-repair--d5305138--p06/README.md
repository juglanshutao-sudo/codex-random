# 班表修复器 · Roster Repair

为社团值班负责人修复小型多日班表。将已承诺席位锁定，录入缺勤，在满足覆盖、资格、可用性、休息和连续上班天数之后，优先保住尽可能多的既定安排。在改动数量相同时，以员工班次数的平方和最小为准。

## 运行

Python 3.10+，纯标准库。在项目目录执行下列命令，输出目录需为新路径。

```sh
python3 cli.py solve examples/club-week.json week
python3 cli.py solve week/next-session.json illness --absent Jo tech-4 --lock desk-1 --lock tech-1
python3 cli.py verify illness/session.json illness/result.json
python3 cli.py solve week/next-session.json conflict --absent Jo desk-1 --lock desk-1
python3 cli.py solve examples/club-week.json cutoff --nodes 12
python3 -m unittest -v
```

五天十席位示例的首次分配目标是 [0,26]，缺勤修复是 [1,28]。被锁定者恰好缺勤时，返回冲突席位和每名员工被排除的理由。复验用同一输出目录下的 session.json 与 result.json。缺勤及锁定选项都可重复，交换人员可以编辑 baseline 并锁定需要固定的目标席位。

## 输入规则

参见 examples/club-week.json。slots 每条含 id、start、end、skill；同一时段需两人即给两个席位独立 ID。employees 的 id、skills、available 分别是姓名标识、技能集合和可出席的席位 ID 列表。baseline 只记录已经有人选的席位；locked 必须是 baseline 键的子集。资格和可用性是硬约束，锁不会豁免冲突。

start/end 使用同一固定 UTC 偏移的本地时间，精确到分钟，允许跨午夜。每人每个开始日期最多一班，休息按前班结束至后班开始计；恰好达到 rest_minutes 合格。max_consecutive 按连续的开始日期计，日期空档中断连续天数。所有历史约束均限于输入窗口；涉及前一天的已知班次可一起输入并锁定，会同时计入公平目标。公平按班次数计，时长不同不折算。

## 输出与退出码

|状态|退出码|含义|
|---|---:|---|
|optimal|0|穷尽或安全剪枝，两个目标均已证明最优|
|infeasible|3|搜索穷尽且没有任何可行解|
|unknown|4|触及节点或时间预算，可带经过验证的当前可行解|
|输入或文件错误|2|命令行给出原因|

result.json 含状态、搜索节点数、目标及分配。dead_end 仅是某个已列明部分分配下的冲突例，整体不可行结论依赖完整搜索。session.json 保存生效输入；有解时 schedule.csv、impact.csv、next-session.json 分别提供日程、逐席位变动与新的修复基线。brief.txt 给出摘要。verify 独立核对日程和目标值，可行性核验不证明最优。unknown 有候选时，请先确认再采纳为新基线。默认 200000 节点，可用 --nodes 及 --seconds 控制；时间限额在进入搜索节点时检查，文件读写和输入校验不计入。放宽预算可从 session.json 重新求解，不保存搜索栈。

## 搜索与证据

按开始时间分配席位。已用人数负荷为 k 时，再分配一次的平方和代价为 2k+1。每个未分配席位至少增加 1；当前已产生的变动不能撤销，故这两个下界支持安全的字典序剪枝。输入限制 365 个席位；组合复杂度随人数及席位数增长，实用规模取决于资格与锁定的密度。可在 evidence 目录查看四类实际运行及 V0/V1 测试。设计、参照和迭代记录在 docs。

## V3 · 在较难修班中证明最优

每个搜索前缀先检查所有待排席位。若同一日的候选人并集不足以覆盖席位，就能提前定位矛盾。原人选可用的「员工、日期」组合数限制可保留承诺的上限。对公平目标，每位员工最多可承担其候选日期数，用递增边际成本 2k+1 在这些上限内分配剩余工作量。这个松弛允许真实约束禁止的组合，因此得到的是可证明安全的下界。推导、验证矩阵和实验顺序在 docs/v3-protocol.md。

```sh
python3 cli.py solve examples/ten-day-repair.json repair10 --nodes 12000
python3 cli.py verify repair10/session.json repair10/result.json
python3 experiments/validate_bounds.py
python3 experiments/benchmark.py
```

|合成算例，同为 12,000 节点预算|V1 节点|V3 节点|V3 结果|
|---|---:|---:|---|
|五天首次排班|8,753|26|最优 [0,26]|
|五天缺勤修复|61|23|最优 [1,28]|
|五天部分发布、有一项必改|1,548|23|最优 [1,26]|
|十天二十席位、有一项必改|12,000（未证明）|51|最优 [1,100]|

十天示例中两版都找到同分解，差别在能否于预算内证明最优。每节点新增前瞻，五天缺勤例的中位墙时反而由 0.20 ms 增至 0.66 ms。三次原始计时、负例及六种算例详见 evidence/v3/bench.json。同机器不同运行的墙时会波动，节点数可复现。

独立枚举在 101 个实例的 1,605 个合法前缀上检查可达完整解的目标及实际下界。339 个不可完成前缀被松弛识别，38 个仍需搜索。仅在输入窗口内精确求解；排班模型不含合同工时、真实跨时区规则或窗口外历史。evidence/ 顶层保留初版证据；当前算法的运行在 evidence/v3/。
