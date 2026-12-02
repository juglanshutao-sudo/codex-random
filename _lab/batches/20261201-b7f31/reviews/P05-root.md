# P05 最终独立回归
/root 未改实现。锁定 eb36096c，项目树 467dd472，在隔离副本运行 11 个测试全部通过。另用 Python tarfile 构造单文件 PAX 归档，两份时间分别为 170.1230000 与 170.123。返回 tar-encoding，计数为空，原拼写保存在 equal_time_spellings。改为 170.123000001 后返回 members 与恰好一个 time。用 lzma 压缩原件，追加普通七字节文字，返回 2、stdout 为空、诊断 unfinished xz stream；改为末尾八个零则接受并返回 compression-only，tar_bytes_equal=true。以上覆盖 V1 独立评审发现和新双层归因。关闭两项问题，通过复验。
