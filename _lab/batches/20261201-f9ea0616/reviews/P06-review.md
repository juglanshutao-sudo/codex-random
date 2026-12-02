# P06 独立实现与交付审查

评审者 /root/p04，未参与 P06 实现。V1 对应冻结提交 a1c6923，lineage.py SHA-256 c2d06c2f0e895c6f868562840212c03ce3f7e14b5a3042def42a231ef0b8d7c4。Python 3.12.14。从项目目录执行 sha256sum -c evidence/v1-source.sha256 三项通过；python3 -m unittest -v 七项通过；python3 lineage.py trace /share/cache/fr/list examples/*.tar.gz 正确列出 L2 add、L3 ancestor-replaced，归因为 share/cache。核读 DESIGN.md、README.md、lineage.py 的路径和白化语义及公开 CLI。

我另行用 Python tarfile.PAX_FORMAT 构造两个合法 gzip 层，第一层有显式目录 usr/share/manual 和普通文件 usr/share/manual/读我，第二层重述同名目录，仅使 PAX mtime 从 100.125 变为 200.125。运行 trace --json 后，子文件内容 SHA-256 与独立 hashlib 摘要一致，并保留 L1 来源。目录历史记录 L1 add 与 L2 directory-attributes，却未显示唯一真正变动的修改时间，使“哪些属性变了”无法从历史得知。已要求 /root/p06 在显式成员保留 PAX 小数秒精度及普通 tar 的整数秒，在文档说明受支持属性与推导目录的差异，复验将针对同一两个归档快照进行。

状态：V1 主流程通过，目录时间字段修正待复验。没有修改被审源码。

V2 独立复验。代码 SHA-256 bbf375952b709959b681bad3b70d465cd3c05a72dae92f26683cfbdd2bb31b8f。再次用两份全新生成的 PAX gzip（mtime 分别为 100.125000000 与 200.125000000），两项 history 的 mtime 均逐字匹配；子文件普通整数 mtime 为 "99"，中文路径和内容 SHA-256 正确，推导的 usr/share 目录无 mtime 字段。python3 -m unittest -q 实跑 9 项通过。原问题已关闭。V3 性能改动如有，另行复核。

V3 最终复验通过。2026-12-01 UTC，Python 3.12.14，lineage.py SHA-256 fdfb96fc18db4991a79c67cfe35094b1c2f2d30e0227f4641e43c91688a8d4d1。python3 measure_query.py 实测在两层各 512 个普通文件的指定查询中向哈希器传入 32,000 字节，报告摘要 a0e79c44ba97f54b47bf8d751c303ea990388c0f5c655bab82a3a3b22086404b，数据口径是散列的载荷而非磁盘 I/O。python3 -m unittest -q 为 10/10。另用 tarfile 独立创建两层 gzip，每层一个 7 字节文字文件和一个 65,536 字节二进制文件。分别查询两个路径，核对 list 与 trace 的最终条目逐字段一致，两份 SHA-256 均匹配独立 hashlib 计算，两个源层的八位小数 PAX 时间在历史内完整。支持文档约定的本地 tar/PAX 命名空间查询、层选择、来源解释及单路径散列节省。未评估真实注册表、镜像挂载或实际端到端 I/O 加速。
