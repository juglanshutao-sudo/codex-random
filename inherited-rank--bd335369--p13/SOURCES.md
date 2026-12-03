# 教材依据与参照

核读日期为 2026-12-03。Pintos 的公开线程测试提供可识别的锁序和预期优先级。本项目的 JSON、Python、时间参数与解说为本次编写；运行只需 Python 自带标准库（PSF License），没有复制或运行 Pintos 的 C 源码。展示数字均来自本项目的离散模型。

| 公开教学用例 | 原内容 | 落在本项目中的位置 |
|---|---|---|
| [Pintos priority-donate-nest.c](https://github.com/wookayin/pintos/blob/master/src/tests/threads/priority-donate-nest.c) | L 持 A；M 持 B 等 A；H 等 B。原注释追溯至 Stanford CS 140 1999 冬季测试。 | [双锁课例](examples/pintos-nest.json) 保留锁序。到达、持续时间、优先级 1/5/9 和无关作业 X 为教学扩展。 |
| [Pintos priority-donate-multiple2.c](https://github.com/wookayin/pintos/blob/master/src/tests/threads/priority-donate-multiple2.c) | 主线程持 A、B。a、c、b 相对优先级为 +3、+1、+5；先释放 A 后仍保持 +5。 | [双捐赠课例](examples/pintos-multiple2.json) 用 31、34、32、36 重表达原优先级差，增加正时长 CPU 块以观察交接。 |
| [Pintos priority-donate-chain.c](https://github.com/wookayin/pintos/blob/master/src/tests/threads/priority-donate-chain.c) | 七级链中，线程 i 向 i−1 捐赠，原例还创建各级干扰者。 | [深链校验](verify.py) 手工设置七条等待边和每级 3 的优先级差，只检查最低级锁主获得 21 与路径长度；干扰者效应用双锁课例观察。 |

## 简报指定的三个实际作品

| 核读材料 | 具体做法 | 对本项目的取舍与差距 |
|---|---|---|
| [Deadline Glass 验证记录](https://github.com/juglanshutao-sudo/codex-random/blob/main/deadline-glass--a93e6c--p14/docs/validation.md) | 对 Uppsala 的 B 响应时间用 4→6→8→8 验算，同时用逐格模型比对事件调度。 | 用手算的经典反转和逆向可达基准逐事件检查，同拍边界须把锁申请和交接列入。没有沿用其周期作业/截止期模型。 |
| [Rendezvous Rings 复现流程](https://github.com/juglanshutao-sudo/codex-random/blob/main/rendezvous-rings--993475da--p02/README.md) | 对同一批键成对比较均匀与热点负载，归档每节点数据，可反算汇总值并 diff。 | 每个 JSON 内嵌同一输入和两个策略的全部状态，保留每个阻塞区间。这里是给定输入的精确过程，没有做跨分布性能推断。 |
| [History Witness 证书回放](https://github.com/juglanshutao-sudo/codex-random/blob/main/history-witness--d5305138--p12/README.md) | 内建回放器独立验证含待定写入的证书，无须重跑搜索。 | 提供有锁名的环见证以及独立的事件核验命令；调度本身由优先级和任务号唯一确定。暂未提供其失败历史缩减功能。 |

三个仓库材料核读时的 Git blob 分别为 `204cd4e81a2aff2f53ba47f2316824e28594aba5`、`7eda30825fcd7a0764d80a0f5262ffb918a5fca7`、`1213c0fb7a83b89cac566bf532f94984f804f73a`。
