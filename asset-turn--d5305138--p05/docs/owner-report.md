# P05 负责人交接

作品路径 asset-turn--d5305138--p05，批次 20261202-d5305138，第 1128 项。主流程入口 desk.py，状态机 counter.py，事务边界 journal.py。README.md 列出命令及限制，docs/design.md 记录官方需求材料。project.json 提供机读索引。

## 可复核结果

| 复核命令或材料 | 观察结果 |
|---|---|
| python desk.py --help | 14 个子命令可见，CLI 无第三方依赖。 |
| python -m unittest discover -s tests -v | 5 项通过。覆盖两个不同进程争抢同一资源、清洁边界、失败改期回滚、历史追加、迟归、重复归还、清洁后即时领取，以及错误备份拒绝。evidence/v1-tests.txt。 |
| python examples/demo.py | 15 次真实 CLI 写入。第一个套件部分损坏归还后 B 整套候补、C 单件晋升；维修本身没有抢走 C 的单件，C 取消后 B 才整套晋升。最终全数还清。重新打开独立 SQLite 文件导入，状态和完整审计一致。evidence/demo.json。 |
| evidence/v0-red.txt、evidence/v0-green.txt | 同一个失败改期测试中，无 BEGIN 的基线泄漏写入，显式事务通过。 |

## 界限与后续

仅本地受信任柜台。队列在成功写入时推进；只读报告显示上次提交时刻。全部历史重放在写锁内进行，尚未对多年历史或高并发读者测量性能。V3 候选为面向大柜台的整套找空档或经基准支持的状态快照优化。V2 等待主代理指定独立评审者并冻结源版本。

## V3 交接

新增 planner.py、tests/test_planner.py、tests/test_plan_cli.py、examples/planning.py、docs/plan-v3.md、evidence/v3-*.{json,txt}。desk.py 增加 find-slot、plan、show-plan、book-plan，counter.py 将计划保存与真实预约放入同一既有审计状态机。README.md、project.json 的运行入口为 python examples/planning.py。既有 V1 业务演练保留。

- python -m unittest discover -s tests -v：10 项通过；432 个穷举和 160 个固定种子日程的分钟占用集合独立验证全部开始点。并发测试创建、修订、采纳都只有一个进程成功。见 evidence/v3-tests.txt。
- python examples/planning.py：逐进程重开柜台；查询得到 10:05，第三方占用后拒绝旧计划，修订后为 10:35；损坏和逾期无确定释放时间，实际归还后只剩 10:55 可开始。备份恢复包含两版计划、预约及库存，审计完全相等。重复生成与 evidence/v3-planning.json 逐字节相等。
- python examples/demo.py：与已冻结 evidence/demo.json 逐字节相等。负责人还在临时证据目录复跑 V1 独立探针，37 个 CLI 调用通过；恢复原 V1 备份，库存和审计相等。结果在 evidence/v3-v1-recheck.json。此复跑不构成 V3 独立评审。

V3 结果以快照逻辑时间及固定序列号为准。未到期持有依赖按期归还；截止时仍在借则显示未知。计划快照和区间解释会随审计备份保存，数据量和重放时间随历史增长。未验证长年负载、掉电、跨站写入。状态保持 implemented_pending_review。
