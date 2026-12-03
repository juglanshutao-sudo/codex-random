# 行集交换

把一列无符号 32 位行号存成 portable Roaring 文件，组合两个谓词的命中行，再按行号、序号或区间查询。运行需要 Python 3.10 或更高版本，产品只使用标准库。

## 用一个交集检索行号

从项目根目录运行。demo.sh 也可通过路径在其他工作目录调用，参数指向演示写入的目录。

```sh
sh examples/demo.sh /tmp/rowset-demo
python3 rows.py info /tmp/rowset-demo/match.roar
python3 rows.py decode /tmp/rowset-demo/match.roar
python3 rows.py select /tmp/rowset-demo/match.roar 2
```

两个谓词的共同成员是 7、65534、65536、65538、4294967295。序号 2 对应 65536，该行的 rank 是 3。输入文本、实际二进制文件和演示输出分别在 examples/、examples/output/、evidence/demo.txt。

| 命令（python3 rows.py 后接） | 契约 |
|---|---|
| encode input.txt output.roar | UTF-8 文本，每个非空行一个十进制 uint32。忽略首尾空白，接受无序和重复行号 |
| decode file.roar | 把全部成员按升序逐行输出到 stdout，可重定向并送回 encode |
| and A B OUT / or A B OUT / diff A B OUT | 读取两个 portable 文件，输出交集、并集、左差集 |
| rank FILE X | 返回小于等于 X 的成员数，X 在 uint32 域内 |
| select FILE K | 返回从零起第 K 个成员，越界时报错 |
| count FILE START END | 返回半开区间成员数，允许 END 为 4294967296 |
| info FILE | 输出 JSON，含全文件大小、总基数、容器分类与逐桶统计 |

文本行、二进制布局、范围参数错误会产生非零退出状态。生成二进制文件先写入同目录临时文件，完成后替换目标。

## 机制与格式

rowset.py 以高 16 位作有序键。无游程 cookie 为 12346，随后是 32 位桶数；游程 cookie 的低 16 位为 12347，高 16 位表示桶数减一，紧随逐位游程标志。每个描述项保存键和基数减一。无游程头总带偏移表，有游程头从四个桶起带偏移表。数组在基数小于等于 4096 时按小端 uint16 写出，位图固定 8192 字节；游程保存起点和长度减一。编码时比较实际载荷大小，游程严格更小时使用它。

全局基数前缀表定位桶，数组用二分与位置查找，位图按位计数并逐个 64 位字定位序号，游程使用起点和累计长度。运算先按键找到候选桶，数组对数组使用局部成员集合，混合数组交集按位探测。游程对游程按位置归并两侧端点，同时处理相等端点，直接计算交、并、差。长连续输出保留为游程，碎片化输出按基数与载荷选回数组或位图。其余组合在单个桶的整型位图上运算并重新选取表示。文本导入会在内存中按桶去重，二进制输入也需要能放入内存。位图 select 最多扫描 1024 个字。本实现面向单份 32 位 portable 文件；容器内核没有 CRoaring 的 SIMD 优化。

## 验收与依据

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_rowset.py
# 以下两项需要单独安装的对照库
python3 -m pip install pyroaring==1.2.0
PYTHONDONTWRITEBYTECODE=1 python3 probe_v0.py
PYTHONDONTWRITEBYTECODE=1 python3 interop.py
python3 -B exchange_runs.py
python3 -B bench_algebra.py
```

- 九个测试方法覆盖手写布局、4095/4096/4097、三个容器类型的九个有序配对及三种运算、确定种子随机成员、非法偏移与损坏载荷、文本错误和原文件保留。65536 个满游程桶通过编解码及查询验证总基数 4294967296。新增回归覆盖左右输入相接游程、已发布目标保留、游程端点重合、边界截断与碎片化输出。现行测试记录见 evidence/v3-tests.txt。
- 外部实测采用 PyRoaring 1.2.0 内置的 CRoaring v5.2.2。evidence/interop.json 记录九组双向文件的全部成员比对、大小、桶型数和 SHA-256。另用 CRoaring 逐值生成文件，经本工具命令行导出文本并重编码，再由 CRoaring 读取并校验所有成员。闭环刻意使用不同的有效容器表示，两个哈希不同。
- 相同 20000 个成员的三组实测中，连续跨桶占 25 字节，步长 65521 的稀疏输入占 199968 字节，单桶偶数占 8208 字节。差异来自桶数、描述表、偏移和载荷。该实验衡量指定输入的编码大小。
- 交换格式的 cookie、偏移表和阈值采用 Roaring Format Specification。https://github.com/RoaringBitmap/RoaringFormatSpec
- 互读使用 CRoaring 的 portable 序列化与恢复，经 PyRoaring 调用。相比原生库，本工具集中于文本导入导出、集合代数与顺序查询。https://github.com/RoaringBitmap/CRoaring
- 分布对照依照 Roaring 作者文献中对稀疏、稠密和长游程的区分设计，三组输入均为可重生成的合成数据。https://roaringbitmap.org/publications/

## 接收游程与性能边界

一个桶内两个游程之间必须至少空出一个值。相邻、重叠、越过 65535 的输入在读取时失败，已有输出文件保留。若两个合法输入的区间彼此相接，取并后合成同一游程。exchange_runs.py 让原生库生成左右文件，经 CLI 运算后由原生库重开，覆盖相接、部分覆盖、跨越 65535、单侧桶和最大行号。交、并、差分别返回 9、92、69 个成员。完整输出在 evidence/v3-exchange.json。

下表为 bench_algebra.py 测得的每次操作中位数（微秒），每格依次为 V2 / V3 / CRoaring v5.2.2。每组在 6 个共同键内按脚本的步长或区间生成，每轮计时 20 次，重复 5 轮。被计时的操作包含结果集合构建，文件 I/O、编解码与比对在计时外完成。

| 分布 | 交集 | 并集 | 左差 |
|---|---:|---:|---:|
| 稀疏数组 | 41.8 / 46.6 / 0.6 | 3646.8 / 3761.9 / 1.6 | 1645.0 / 1556.6 / 0.7 |
| 连续游程 | 136.5 / 14.0 / 0.6 | 140.4 / 16.2 / 0.6 | 108.9 / 14.7 / 0.6 |
| 稠密位图 | 68.7 / 82.0 / 2.8 | 66.7 / 71.1 / 2.1 | 81.8 / 90.7 / 2.2 |

连续游程的三种操作分别加速 9.74、8.64、7.41 倍。稀疏、稠密样本没有一致提升；单次运行受系统负载影响。九组结果均在 CRoaring 重开后比对全部成员，前后输出文件哈希逐一相等。原始计时及哈希见 evidence/v3-bench-before.json、evidence/v3-bench-after.json。复测旧内核时，将 bench_algebra.py 放入 V1 快照（dd4078be）的项目目录，使用相同解释器运行。V2 仅改变错误输入检查，本组使用合法文件。大量短游程、真实谓词输入和端到端磁盘吞吐需要分别测量。

## 许可证

本项目原创源码、示例和文档以 MIT 许可证发布，见 LICENSE。运行时 Python 依其 PSF License。可选测试依赖 PyRoaring 为 MIT，内置 CRoaring 使用 Apache-2.0 或 MIT，由外部安装提供。
