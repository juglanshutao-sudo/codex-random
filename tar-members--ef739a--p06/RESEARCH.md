# Initramfs 需求与参照

资料查阅于 2026-12-01 UTC。服务对象是分发 Linux 镜像或维护启动包的工程师。他们需要核对一个仅有零字节记录的名字究竟对应什么数据，并且不能混淆独立生成段内重用的 inode。

| 参照与查阅范围 | 观察 | 设计选择 |
| --- | --- | --- |
| [Linux 内核 initramfs buffer format](https://docs.kernel.org/driver-api/early-userspace/buffer-format.html)，格式语法、字段和硬链接段落 | 同组数据允许出现在任意位置。后一个非空数据覆盖前一份。遇到 `TRAILER!!!` 时重置硬链接表。 | 按设备号和 inode 延后解析，根据实际数据源计算映射，单独报告不同数据副本和缺少组成员的现象。 |
| [dracut 的 lsinitrd 手册](https://man7.org/linux/man-pages/man1/lsinitrd.1.html)，读了内容检查、大小和 early 部分的说明 | 发版维护者有列出镜像、检查指定文件及区分 early 段的现有操作。 | 一次读取整幅输入，保留每条成员的位置、声明数据长度、逻辑长度以及来源成员，用 JSON 供下游检查。 |
| [libarchive 的 cpio(5) 格式参考](https://manpages.debian.org/bookworm/libarchive-dev/cpio.5.en.html)，查阅 SVR4 new ASCII 与 CRC 条目 | 每个名字与数据字段之间有四字节对齐。CRC 变体使用字节加和。 | 核查头、对齐、大小和校验值。用独立的 libarchive 读写实现交叉验证样本。 |

前两个工作流和格式约定是直接依据。结合两者，零字节占位记录可能在逐项大小清单中被误解，这一结论是设计推断。尚无用户访谈或使用量证据。原 tar 选题因共享登记冲突被替换，早期依据和探查留在 `superseded-tar/`。
