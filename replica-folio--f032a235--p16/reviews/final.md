# P16 V3 独立终验 · 通过

2026-12-02 02:19 UTC，独立评审 /root/exchange_finish。git archive b6645160714b146a0bc6de90d511b6265c4242a5 replica-folio--f032a235--p16 解至 /tmp/xrfinal/16。Linux 6.18.64，Python 3.12.14。

- 重跑初审外部脚本 python /workspace/scratch/f032-reviews/P16/probe.py /tmp/xrfinal/16。合法六种顺序叠加重试、重开均得到「⚓潮」。同 actor 冲突再现时，两个 --since 导出各退出 2，均报告 conflicting history through writer/1，SX、SY 分别保留，全量复查也返回具体 writer/1。用旧版仅计数回执仍可原协议导出，已同步副本给零操作。
- 512 个正序、已就绪操作的单条投递与整包导入在复用初审脚本中分别为 7.90、6.75 ms，均达相同正文；初审同一形状约相差 114 倍。另实际运行 python -B -m evidence.packet_shapes，512 个逆序单附件按次/一起提交均整合 512 次，读取直接依赖数为 262657/1025，此轮三次中位为 224.520/4.851 ms。正序的同一工作量两种事务方式均读取依赖 512 次。逐个逆序发送仍需反复扫描；一次批量提交作为已有完整附件时的操作入口有效。
- 自建空快照，用 CLI 一次导入「右差量、左差量、底稿、故意与底稿冲突的末附件」；退出 2 指向 lin/1，快照 SHA-256 前后相同。之后传「右、左、右」，重开 inspect 显示正文空、向量空、4 个待接操作；再一次导入「底稿、底稿」，打开生成的磁盘快照和 inspect，正文为甲梅林，lin=4、mei=2，pending=0、墓碑 1。sh examples/exchange.sh 同样通过。python -B -m unittest discover -s tests -q 为 11 项通过。实测时间仅描述本机内存负载。
