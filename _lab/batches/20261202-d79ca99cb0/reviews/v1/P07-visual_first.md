# P07 Gage Columns 独立普通评审

独立评审 /root/visual_first。目标是离线拆开 NWISweb 多序列原值与标记，可靠恢复可共享的 RDB 快照。冻结 eeb16b96b50ea8a6b18db794d6251d3d1054754d，逐文件取自 Git 对象。Linux x86_64 / Python 3.12.14。独立复现 python /tmp/d79-inputreview/independent.py 07，日志 /tmp/d79-inputreview/P07.log。

创建带 UTF-8 BOM 和 CRLF、末行无换行的 208 字节 RDB。同站同一墙钟时间 EDT/EST 两行，参数 00060 的描述符分别 17、32。32 的代码列在前、值在后；17 没有代码列。通过 inspect/export/verify/restore 以及 Python csv 读回观察长表。四行保留 000.90、Ice、空值、0.91，限定符状态 no-column / present / no-column / blank，原有 A,e 保留；两时区可区分。普通输入逐字节恢复，SHA-256 4a6a850cd23d0921fa0ce3168eaaf2072155132bc2d0bca8f1ab851f7dd93e2b。删除一个字段后返回 2、精确报第 3 行 7/8 且不留 ZIP。原套件 8/8。

可重现的数据回读缺陷：普通字段 note 声明 160000s、实填 140000 个字符。成功 export 返回 0 并生成 long.zip，但 verify 返回 2：“field larger than field limit (131072)”。实际运行 restore long.zip long-back.rdb 同样返回 2 和相同错误。gage.py 的 read_table 能接受该字段，load_csv 读档沿用 Python csv 的默认上限，与 README 承诺保留普通字段和可恢复存档冲突。建议让读取支持已接受的源字段宽度，或明确一致的限制并在发布前说明拒绝。复验 131071/131072/131073 与 140000 字符的普通备注和值字段，可成功导出的每件都要 verify 并逐字节 restore。
