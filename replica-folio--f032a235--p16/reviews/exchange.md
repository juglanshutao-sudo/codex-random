# P16 独立功能初审

2026-12-02 02:12 UTC，评审任务 /root/exchange_finish，未参与开发。git archive 06e13ccad12dc5d31a95b676741eb806b5b7df51 replica-folio--f032a235--p16，再到 /tmp/xr2/replica-folio--f032a235--p16 独立运行。Linux 6.18.64、Python 3.12.14。sh examples/exchange.sh /tmp/xr2/demo16 实测「before seed: 2 pending operations; version {}」「after exchange: 甲梅林」「integrated: {'lin': 4, 'mei': 2} | tombstones: 1」。python -m unittest discover -s tests -q 为 9 项通过。

随附 probe.py 为本次外部复现，运行 python probe.py /path/to/project。自建底稿「⚓a」，左侧删除 a、右侧在 a 后插「潮」，底稿/左/右三包全部六种到达顺序各重复首包，且每步序列化、重开，均得到「⚓潮」且无待处理项。传入已删除锚点后插入的处理符合约定。

1. **相同 actor 分叉时，常规增量握手隐藏冲突。** folio/__init__.py:132–133、188–192、199–205。两次从同一 seed 各执行 fork 到不同文件，但重复使用 actor=writer；两侧各在位置 1 插入 X/Y。按 README 推荐步骤各导出向量、互传 --since 差量、import，每步退出 0，两个包都是空，最后正文 SX 与 SY。改发全量时才有冲突提示，退出 2。唯一 actor 是明载的使用前提，未发现合法唯一 actor 下的收敛失败，但误复制旧快照正是说明书给出的冲突场景。建议给向量加可核对的前缀摘要，或对外提供易运行的双方历史一致性校验与分歧提示。复验相同计数不同负载时，握手或明确核验指令应指出 writer/1，保留两个文件；普通重试、稀疏转发、旧格式读取照常。
2. **合法小包连续导入会为相同稿件反复扫描全历史。** folio/__init__.py:199、212–237。固定 actor 单次插入 n 个 z，另一个副本顺序接收 n 个单操作包，比较同一操作集一次导入；两端正文完全一致。本次三次中位数（不含磁盘、源端构造）n=128 为 19.63/0.63 ms，n=512 为 296.58/2.60 ms，分别约 31 与 114 倍。主机负载会影响绝对时间。建议在无依赖缺口的追加情形增量整合，保留环检测、冲突包整包回滚、已删锚点与重放语义；报告固定工量和分包形状的对照实测，优先用处理操作数说明算法变化。
