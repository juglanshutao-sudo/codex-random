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
