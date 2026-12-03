# 逐列会合 · 多表联接执行器

给查询引擎学习者的 Python 命令行实验。给定若干带列名的整数关系和一份变量顺序，执行器逐层展示哪些键能同时满足当前相关的表，并输出完整的自然联接结果。可在同一输入上比较换序后的开树次数、查找次数，以及二元计划的中间表行数。用 [seek 轨迹](#查看-seek-实际跳转) 解释死路，用 [计划实验](#找出物化中间行总数最少的计划) 找出完整的表序。

## 运行一笔查询

在本目录使用 Python 3.8 或更新版本，只需标准库。以下命令分别执行查询、重开其结果、并排比较两种列序。

```sh
python3 -B loom.py run examples/tiny.json --order b c a --trace 8 --binary-plan R S T -o /tmp/prefix-loom-result.json
python3 -B loom.py run /tmp/prefix-loom-result.json --order a b c
python3 -B loom.py compare examples/skew.json --order a b c --order b a c --binary-plan R S T
```

第一条命令导出可再次加载的 JSON。查阅其中的 `hit_prefixes`，全局列序是 `b,c,a`，首个命中 `[0]` 表示 b=0 同时存在于 R 和 S。随后 `[0,1]` 与 `[0,1,1]` 依次加入 c 和 a。分支用尽后回到 b=0，尝试 c=2，得到第二行 `[0,2,2]`。输入 R 含一条重复行，输出恰有两行。完整输出见 [tiny-result.json](evidence/tiny-result.json)。

输入文件包含 `relations` 数组，每个表含唯一的 `name`、有序的 `columns` 和等宽的 `rows`。行是有符号 64 位整数的数组，支持负数。表名、列名接受区分大小写的 Unicode 标识符。表内列名唯一，共名列按值相等匹配，不相连关系取笛卡尔积。零列关系 `rows:[[]]` 表示真，`rows:[]` 表示假；至少提供一个表。最小三角样例见 [tiny.json](examples/tiny.json)。

`run` 缺省按各列首次出现的顺序输出，`--order` 必须覆盖全部变量且每个变量出现一次。结果按指定列序的整数元组升序排列。直接运行会将 JSON 写到标准输出。`--trace N` 保留最先命中的 N 个前缀，默认 32，0 关闭，余量记入 `unrecorded_hits`。前缀只通过当前层约束，后续变量仍可能导致死路。各表的建树统计、每一层当前参与的表名和计数分别可在 `build`、`levels` 中查得。`compare` 可重复传入 `--order`，缺省枚举所有排列，超过六列需显式指定比较的次序。`--binary-plan` 按指定表序实际物化左深二元联接，要求每个表名出现一次。

## 实现及计数口径

按全局顺序投影各表列，去重，按行排序后插入前缀树。每个节点保留升序子键。到达一个变量时，仅打开含该变量的表的当前节点。各表游标按首键排队，落后者二分 seek 到当前最大键。待最小键追平最大键，所有游标即在同一键上。子树枚举完毕，恢复父层游标并前进一格。显式栈保存每个父层的迭代器，缺列关系在该层保留原节点。源码见 [engine.py](engine.py)。

| 字段 | 计数口径 |
| --- | --- |
| `projected_cells` | 建索引时读取的输入单元数，含重复行 |
| `input_rows / sorted_unique_rows` | 原始行数 / 交给排序的去重行数 |
| `trie_edges` | 新建子边数量，根节点不计 |
| `opens` | 每次进入该层，每个参与关系各计一次，有空节点也计 |
| `seeks / keys_skipped` | 落后游标调用二分查找次数 / 由这些调用跳过的键数，含跳至末尾 |
| `nexts` | 每个共同键的子树消费完毕后，一次游标推进，含推进至末尾 |
| `hits` | 当前层所有参与关系共同接受的键次数 |
| `binary_stages[].rows` | 指定左深计划每步产生的实际去重行数，第一项是首个输入表的去重行数 |

这些指标是逻辑工作量。二分内部比较、初始游标排序、分配内存、字典开销与计时不纳入 opens 或 seeks。实验把建树计数单列，同一组行换序可能创建不同数量的边。实现把输入、去重索引与输出驻留内存，二元基线还保留当步中间关系，适用范围为可放进内存的教学数据。

## 可复现实验

研究假设是偏斜键会令某些二元物化顺序产生远多于最终结果的中间行，而改变全局变量顺序会影响前缀树工作量。固定种子 7715，以下均取 n=32。偏斜组按 R(a,b)={(i,0)}、S(b,c)={(0,j)}、T(c,a)={(i,i)} 构造，每张表用种子打乱行序。稀疏组各表独立均匀抽取 96 个整数对后去重。输入文件包含实际样本和参数。分别见 [skew.json](examples/skew.json) 和 [sparse.json](examples/sparse.json)。

| 数据 | 列序 | 结果行 | 建树边 | opens | seeks | R⋈S 中间行 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 偏斜 | a b c | 32 | 161 | 130 | 63 | 1024 |
| 偏斜 | b a c | 32 | 130 | 68 | 63 | 1024 |
| 稀疏 | a b c | 20 | 369 | 246 | 374 | 282 |
| 稀疏 | c a b | 20 | 364 | 224 | 315 | 282 |

偏斜组固定 b=0，使 R⋈S 先生成所有 i,j 对，最后由 T 筛回对角线。改为 R⋈T 再联 S，三步物化规模为 32、32、32，给出了二元计划同样可以避免膨胀的反例。先访问 b 降低该样本的打开次数，seek 次数却相同；两个指标要分开辨读。稀疏组中 `c b a` 的 opens 最少（202），`c a b` 的 seeks 最少（315）。这些数据无法推出普遍最优顺序或运行时间优势。两组六种列序的原始明细见 [偏斜记录](evidence/skew-orders.json) 和 [稀疏记录](evidence/sparse-orders.json)。

运行全部实验和独立验证。生成器会重建本目录两个数据文件及两份比较记录。

```sh
python3 -B experiment.py
python3 -B verify.py
python3 -B loom.py compare examples/skew.json --order a b c --binary-plan R T S
```

核验使用独立内存 SQLite，列声明为 INTEGER NOT NULL，用 NATURAL JOIN、SELECT DISTINCT 和显式 ORDER BY 比较逐行有序结果。每组预设和 80 组种子 19081 的随机关系都遍历全部变量排列。还覆盖重复行、空表、空元组、非相连关系、缺列、大小写列名、64 位边界、游标计数、无效结构、保留旧导出和真正重开查询。Python 3.12.14、SQLite 3.53.1 的运行记录见 [verification.txt](evidence/verification.txt)。

## 参照、差距与使用条件

- Veldhuizen 的 Leapfrog Triejoin 第 3 节给出有序迭代器的 seek、next 和按层打开与返回。本程序实现可观测的内存枚举器。论文的复杂度分析依赖其模型，本文只报告上述实测指标。[论文](https://openproceedings.org/2014/conf/icdt/Veldhuizen14.pdf)
- EmptyHeaded 用图案查询分析图上的集合求交和偏斜邻接表，从中取得三角输入与观测需求。实验使用自生成整数，未复制该系统代码或引入其压缩、并行执行机制。[论文](https://ppl.stanford.edu/papers/emptyheaded.pdf)
- SQLite 的 SELECT 文档说明共同列过滤及 DISTINCT 消重。验证以独立 SQL 执行结果为参照。[SQLite 文档](https://www.sqlite.org/lang_select.html)

历史项目 bag-ledger 处理多重集行重数，delta-choir 传播带符号增量。本程序处理静态整数集合，以多表共同前缀的访问成本为观察对象。实现与生成数据为本项目原创，仅列链接供查阅，第三方文章适用各自许可。运行无需外部数据、服务或安装包。验证限于命令行与本机内存数据库。各阶段可在 [阶段记录](STAGES.md) 复查。

## 查看 seek 实际跳转

```sh
python3 -B loom.py run examples/seek-gap.json --order g x --trace 8 --seek-trace 20
```

`--seek-trace N` 按真实执行顺序保存至多 N 次二分 seek，默认 0。每条记录含正在求交的列、已绑定的前缀、关系名、原键、目标键、抵达键（耗尽为 null）和跳过键数。前缀的列名按 `order` 的相同位置解释。在 g=1 分支，R 从 1 追 3，落在 5；S 从 3 追 5，落在 7；此时 R 从 5 追 7 耗尽。因此命中前缀 [1] 没有最终行。此示例共 6 次 seek、8 个被跳过的键。将限额缩小至 2，只保留最先的两次，`unrecorded_seeks` 为 4，层计数与结果行保持一致。[原始轨迹](evidence/v2-after.json)

## 找出物化中间行总数最少的计划

```sh
python3 -B loom.py plan examples/greedy-trap.json
python3 -B loom.py compare examples/greedy-trap.json --order a b c --binary-plan R S T U
python3 -B plan_study.py
```

`plan` 选择**二元物化的表序**。与 `run --order` 选择的**前缀树变量序**是两项独立实验。对给定 1 至 7 张表，目标函数为每步结果的行数之和，排除首张输入和最后输出。例如四表计划 R,S,T,U 的代价为 |R⋈S| + |R⋈S⋈T|。并列时依表名的 Unicode 字典序取首个完整表序，1 至 2 张表的目标恒为零。报告列出每个真子集的实际基数（两表起）、方法、最优序和逐步代价。

两表子集对各表的完整输入行去重，按共同列统计频数。某键在两侧各有 m 与 n 行，就贡献 m×n 个组合，无需生成这些行。无共同列时，仅有一个空键桶。更大子集用前缀树枚举计数，在终层递增计数器，不保留输出行；`compare` 也使用这条路径。对每个子集 S 尝试最后加入的所有表 t，将 S 的中间行数加入 S−{t} 的最优代价。自然联接的子集结果与联接顺序无关，使这项加法递推可以得到所有左深表序中的最小值。

| 四表固定反例 | 两表结果 | 三表结果 | 中间行总数 | 最终行 |
| --- | ---: | ---: | ---: | ---: |
| 首步最小的 T,U，随后选 S,R | 7 | 25 | 32 | 18 |
| 全局最优的 R,S,T,U | 12 | 18 | 30 | 18 |

反例中 T⋈U 是唯一最小的两表组合，继续加入 S 已是该起点下最省行数的选择。SQLite 穷举 24 个表序后核实，允许第一步多出 5 行，可令第二步少 7 行。另将偏斜构造放大到 n=5,000，两表中间行分别为 25,000,000、5,000、5,000。频数法直接返回这些基数，对大样本没有实际生成 2,500 万行。研究脚本保留四表样例的 SQLite / 物化逐步行数，以及放大偏斜样例的参数和原始计划。[反例输入](examples/greedy-trap.json) · [求得的计划](evidence/v3-trap-plan.json) · [所有对照记录](evidence/v3-plan-study.json)

该目标不折算建索引时间、首表扫描、元组宽度或内存峰值。子集数随表数指数增长，三表及以上的子集仍需实际枚举其结果再计数；即使最后输出很小，也可能产生大量枚举工作。这是有限规模的精确比较工具。
