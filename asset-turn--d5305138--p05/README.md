# 周转器材台 · Asset Turn

一个实验室借还柜台可以用一份 SQLite 文件管理带序列号的器材。预约 FIELD 套件时，摄像机和麦克风必须同时可用。只归还损坏的摄像机时，系统保留麦克风的持有人，把摄像机转入维修，并在同一次提交中重新匹配候补。

需要 Python 3.10+ 和其标准库 sqlite3。以下命令在本目录运行；无需安装依赖或启动服务。

```sh
python examples/planning.py
python examples/demo.py
python desk.py --help
python -m unittest discover -s tests -v
```

演示使用临时柜台并自动清理。每次操作都会启动一个新的 CLI 进程。示例通过断言核对冲突拒绝、部分归还、两次升迁、恢复后全部历史相等。可对照 [完整演练收据](evidence/demo.json)。

## 找整套器材的第一个可用时段

运行 `python examples/planning.py` 可看到一次从找空档、临时冲突、改期到维修归还的完整流程。摄像机要清洁 10 分钟，麦克风要清洁 5 分钟；在交错的预约间，15 分钟的现场拍摄最早能在 10:05 开始。另一位借用人抢先预约摄像机后，采纳原建议会被拒绝。重新计算后才得到 10:35 的新时段。[演练输出](evidence/v3-planning.json)

对一个已有 FIELD 套件的柜台，下例查询 09:00–12:00 内能容纳 30 分钟使用的全部开始时间，再保存名为 shoot 的建议。下例和所有预约命令接受带时区的整分钟；请换为当前柜台之后的日期。

```sh
python desk.py --db lab.sqlite find-slot FIELD 30 2030-05-04T09:00Z 2030-05-04T12:00Z
python desk.py --db lab.sqlite plan shoot FIELD 30 2030-05-04T09:00Z 2030-05-04T12:00Z
python desk.py --db lab.sqlite show-plan shoot
python desk.py --db lab.sqlite plan shoot FIELD 20 2030-05-04T09:30Z 2030-05-04T12:30Z --revision 1
python desk.py --db lab.sqlite book-plan shoot 2 SHOOT-A Mina
```

| 结果字段 | 如何解读 |
|---|---|
| earliest、start_ranges | earliest 是最早使用时段，归还端点排除。每个 first、last 是固定时长的首末合法开始分钟，两个端点均可选择。使用必须在搜索窗口内结束，清洁允许延伸出窗口。 |
| blockers | 指出具体成员、已有预约和被排除的开始分钟。另一笔预约前也要为本次归还留下清洁时间。 |
| assumptions、unknown | 未到期的在借件按预计归还时间预测。已到期仍未还、维修无完成日期时列出具体成员、原因，整套 earliest 为空。 |
| status | available 有可行时段；no-slot 为已知日程覆盖所有开始点；unknown 有未定解除的限制；too-short 表示使用时长已超过搜索窗口。 |

`find-slot` 和 `show-plan` 不推进逻辑时间。命名计划是可重开的快照；同名编辑要传当前版本，可替换目标、时长和时间范围。已保存的快照不会自动更新，`book-plan` 在事务中只尝试当时保存的最早起点；如果已过时、修理中或有人先订，返回错误并保留原计划。固定套件成员在建立后不可修改。要替换器材可用新的套件名创建或修订计划。每个快照版本及采纳记录随审计导出，旧版无计划的备份也能导入。含 V3 计划的备份请使用本版或兼容版本恢复。

## 建自己的柜台

```sh
python desk.py --db lab.sqlite asset CAM-7 --clean 15
python desk.py --db lab.sqlite asset MIC-2 --clean 5
python desk.py --db lab.sqlite kit FIELD CAM-7 MIC-2
python desk.py --db lab.sqlite reserve A Mina FIELD 2030-05-04T09:00Z 2030-05-04T10:00Z
python desk.py --db lab.sqlite reserve B Luis CAM-7 2030-05-04T09:30Z 2030-05-04T10:30Z --wait
python desk.py --db lab.sqlite report
```

把示例日期换成实际的将来时段。实际办理交接时执行下列命令，可在原预约窗口内领取。损坏说明与维修完成各留一条记录。

```sh
python desk.py --db lab.sqlite checkout A
python desk.py --db lab.sqlite return A CAM-7 --damage 'mount cracked'
python desk.py --db lab.sqlite return A MIC-2
python desk.py --db lab.sqlite repair CAM-7
python desk.py --db lab.sqlite audit
python desk.py --db lab.sqlite export handover.json
python desk.py --db recovered.sqlite import handover.json
```

| 命令 | 柜台规则 |
|---|---|
| asset、kit | 序列号和套件名共享命名空间。套件绑定固定成员。清洁时长按件计、单位为分钟。 |
| reserve、adjust | 时段包含起点、不包含终点。末端另加每件清洁时长。改期失败保留原时段，成功收据保留前后值。 |
| checkout、return | 领取整单，按单号和序列号逐件归还。所有件还齐后关闭。实际归还时间决定清洁完成时间。 |
| quarantine、repair | 未借出的故障件可主动隔离。已借出的件由 return --damage 办理。维修完成与清洁完成分别判断。 |
| cancel、tick | 取消未领取预约或退出候补。tick 推进柜台时间和队列。 |
| report、audit | report 显示实物状态、在借单号、未还序列号和候补逐件冲突；audit 按提交顺序给出输入与变化。 |
| export、import | JSON 格式版本为 asset-turn/1。导出只新建文件；恢复仅接受空柜台，先重放并核对全部派生事件。 |

默认写入时间是系统当前 UTC 整分钟；重现历史演练时在子命令前传 `--at 2030-05-04T08:00Z`。支持带时区的 ISO 8601 整分钟时间，拒绝时间倒退。查询展示最近一次成功办理后的快照；开柜时用 `tick` 刷新过期与迟归。每次写操作均刷新队列，失败时连同刷新一起回滚。成功输出 JSON，校验冲突写 stderr，退出码 2。

## 预约与持有的区别

- 一件器材可以在预计归还加清洁时间之后有下一笔预约。到期时仍有未还件，系统保守地将依赖该件的未领取预约转入候补，直到实际归还及清洁条件满足。
- 候补按原申请顺序检查，无法满足的整套申请不会阻挡其他可满足的单件申请。若原开始时间已过，可以在剩余窗口内领取。到结束时尚未领取则过期。
- 预约不使用同类器材替换。此版本适合一个受信任的本地柜台，所有命令在数据库写锁内重放整个操作历史，审计能复查操作与结果，不能防范有文件写权限的人篡改全部数据。数据库与 JSON 备份含借用人资料。
- 需求依据及设计见 [技术设计](docs/design.md)，测试与迭代见 [迭代记录](docs/iterations.md)。
