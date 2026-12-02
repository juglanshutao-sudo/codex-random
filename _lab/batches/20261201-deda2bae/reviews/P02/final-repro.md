# P02 V3 最终独立复现

实际 task ID `/root/science_repro`，独立评审丙，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14，仅标准库。冻结 commit `947511109cf39c7cd95158fb4f8197a02d410587`、项目 tree `4080e95193e0f5ee53051a4d38e9d9a74342d03c`。从 `/workspace/intake-deda/snapshots/P02/947511109cf3/lexicon-restarts--deda--p02` 运行，`d=/tmp/independent-deda/p02v3`；V1 条件与结果保留于同目录 repro.md。

## 实跑与公开数据

```sh
python -B -m unittest -v
python -B study.py > "$d/study.csv"
python -B extended.py > "$d/extended.csv"
cmp evidence/study.csv "$d/study.csv"
cmp evidence/extended.csv "$d/extended.csv"
awk -F '\t' '!/^#/ && NF>=3 {print $3}' /usr/share/zoneinfo/zone1970.tab | LC_ALL=C sort -u > "$d/zones-independent.txt"
cmp "$d/zones-independent.txt" data/zones-2026c.txt
```

4 项测试通过。原 16 行和新 32 行实验均逐字吻合；本机 tzdata.zi 首行为 `# version 2026c`。外部 zone1970.tab SHA-256 为 `77b5e45415fa684fcc42de3421a6b0f15cc9b2c137f258083850346e8f76eea8`；独立抽出的 312 行与随附语料同为 `ec9a80be2ba5f2757260846b0dbf9b5185c1aeb08eb9bc8489f73ea948cb7b80`。extended.csv SHA-256 为 `fb1eff2dc6a20965ae2a01bbbd44947edf8dfe368b216df9f929988fa2843f4a`。32×4096 共 131072 次扩展查询。在 CSV 逐行验证目录、记录头与后缀均值之和等于逻辑取数。

## 敏感性与原反例

恢复 repro.md 的两词前缀 3、4、5 字节边界，完整/差分总长度仍为 (33,34)、(35,35)、(37,36)。只查 4096 个 path/0000…path/4095 中的首词时，k=4→64 的完整比较键长仍由 99 降至 63。扩展成每隔 64 个词抽样、50% 近邻落空后的独立复算如下。

| 条件 | 值一 | 值二 |
|---|---:|---:|
|分层、均匀，k=4→64 平均键长|446.3423|1440.2520|
|分层、热点，k=4→64 平均键长|308.2583|230.7368|
|公共时区、均匀，k=16→64 平均编码取数|192.2021|404.4885|
|公共时区、热点，k=16→64 平均编码取数|109.5796|63.5061|
|公共时区、差分文件，k=16→64 字节|3687|3486|

公共词库 k=16 的完整词文件为 5584 字节，差分节省 33.97%。**判断**　支持热点分布反转及公共语料压缩比例减少的描述。两个查询分布均为合成，实际用户访问、物理 I/O 和运行延迟尚无测量。
