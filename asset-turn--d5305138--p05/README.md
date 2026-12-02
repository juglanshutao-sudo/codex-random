# 周转器材台 · Asset Turn

一个实验室借还柜台可以用一份 SQLite 文件管理带序列号的器材。预约 FIELD 套件时，摄像机和麦克风必须同时可用。只归还损坏的摄像机时，系统保留麦克风的持有人，把摄像机转入维修，并在同一次提交中重新匹配候补。

需要 Python 3.10+ 和其标准库 sqlite3。以下命令在本目录运行；无需安装依赖或启动服务。

```sh
python desk.py --help
python examples/demo.py
python -m unittest discover -s tests -v
```

演示使用临时柜台并自动清理。每次操作都会启动一个新的 CLI 进程。示例通过断言核对冲突拒绝、部分归还、两次升迁、恢复后全部历史相等。可对照 [完整演练收据](evidence/demo.json)。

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
