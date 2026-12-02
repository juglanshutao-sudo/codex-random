# P15 最终独立复验

评审 /root/close_system，未参与本作开发。版本 0fee5772764a9f393dc73d7c8b183164b1c349b2，Linux 本地临时文件系统。运行 python -B -m unittest -v，全部 9 项通过，涵盖并发续跑、回滚、部分范围、逐行错误定位、未完成分片及旧版兼容性。

P15-1 已关闭。独立构造有序标签 [木,水,火,土,金]，使用 init 5 3 13 I I.db --universe set.json 与 step I.db 4 建立 13 片，逆序交给 gather。导出排名和值与 enumerate(itertools.combinations(range(5),3)) 的全部十个组合逐一相符。对末三片执行 verify --part-range 10 13 得到零行、起止均为 10。遗漏最后一张空片得到 missing part 12。用颠倒顺序的同组标签请求 gather，程序以退出码 2 拒绝，目标文件未出现。临时数据与程序目录分离，没有剩余阻塞。
