# 时区词库

2026-12-01 从本机 tzdb 2026c 的 zone1970.tab 提取第 3 列。该文件题头明示公有领域；名称表只包含 1970 年以来区分的代表时区，未含所有别名。上游发行包：[IANA tzdata2026c](https://data.iana.org/time-zones/releases/tzdata2026c.tar.gz)。

来源版本由同目录 tzdata.zi 首行确认。输入 zone1970.tab 的 SHA-256 为 77b5e45415fa684fcc42de3421a6b0f15cc9b2c137f258083850346e8f76eea8。提取产物共 312 行，SHA-256 为 ec9a80be2ba5f2757260846b0dbf9b5185c1aeb08eb9bc8489f73ea948cb7b80。实验直接读取随附快照。

```sh
awk -F '\t' '!/^#/ && NF>=3 {print $3}' zone1970.tab | LC_ALL=C sort -u > zones-2026c.txt
sha256sum zone1970.tab zones-2026c.txt
```
