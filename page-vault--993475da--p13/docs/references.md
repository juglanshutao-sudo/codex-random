# 三个存储系统如何影响实现

2026-12-01 阅读项目维护者的设计资料，以下比较限于文档。三个系统均未在本项目中部署或作性能跑分。

| 系统与所查位置 | 文档中的机制 | Page Vault 的实现决策与差距 |
| --- | --- | --- |
| [bbolt README，Reading the Source / Tx.Commit](https://github.com/etcd-io/bbolt#reading-the-source) | 事务将变更节点写出并同步，写带递增事务号与校验的元数据，再次同步。 | `Vault.batch` 显式保留两个调用，崩溃实验记录每次屏障的顺序。这里持锁期间独占写者，未实现 bbolt 的并发只读快照和空间回收。 |
| [WiredTiger 11.3 Block Manager，Checkpoint](https://source.wiredtiger.com/11.3.0/arch-block.html) | 部分页在检查点间共享，写干净页以外的修改页，先子后父，因此父块能存入新地址。块中包含校验信息。 | 无修改子树保留同一页号，最终可达的脏节点递归后序落盘。测试在多层树中修改一个已有键，新增页数与树高度相等。本引擎选择固定页和尾部追加，V3 通过复制两代可达页到新文件来回收历史空间；WiredTiger 在检查点合并后释放可用区间，适用于在线复用。 |
| [SQLite Atomic Commit，§8 Testing Atomic Commit Behavior](https://www.sqlite.org/atomiccommit.html#testing_atomic_commit_behavior) | 模拟不完整扇区、乱序写入、异常终止，并逐次重开验证事务原子性。 | 实验用实际写序列构造丢失或乱序持久化的扇区集合，另用真实子进程终止。两者都重开并对照独立键值映射。模拟覆盖一笔事务的指定扇区切点，SQLite 文档中的 VFS 覆盖范围更广。 |

文档中的机制指导了实验选择。本项目支持的原子性范围由自己的故障模型、实现和可复现记录界定。
