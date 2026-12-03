# P15 · 多表联接执行器独立评审

批次 20261202-513aa26c7a，任务 P15，评审者 /root/systemqa。被审提交 `03dae2a41efbe0e28103436cc9344cc739b46113`。环境 Linux 6.18.64 x86_64、Python 3.12.14、SQLite 3.53.1，2026-12-03 UTC。

**结论**　整数集合自然联接、不同变量序的访问指标、前缀截断及二元物化对照，在以下样本均与独立核对一致。可进一步让学习者看到具体哪次 seek 造成计数变化。

## 输入、算法与证据

在项目根运行 `python3 -B reviews/independent-probe.py` 及 `python3 -B verify.py`。独立探针经 run/compare/导出/重开实际执行，另外在 SQLite 建表，并从原始行投影独立计算逐层命中键和打开数。原回归 7 组通过。完整样本与逐序数值见[探针](independent-probe.py)、[24 种序的输出](independent-v1-raw.txt)、[回归记录](independent-v1-regression.txt)。

- 新建 4 表、4 列，含大小写不同的 A/a、Unicode β、负键、重复行与无法延伸的前缀。每种全局排列的 3 行有序答案都与 SQLite DISTINCT/NATURAL JOIN 对齐。SQL 内部列单独映射，从而保留产品约定中的大小写区别。各层 opens/hits 与按原行穷举投影吻合，保留的 5 个深度优先前缀以及丢弃条数也准确。默认 compare 返回全部 24 种序。
- 补入不相连一元表和零元真后有 6 行，导出并换序重开仍为 6 行；另加零元假得到 0 行且无 open。重复列序返回 2，旧导出按字节保留。新偏斜组 n=17 的两种物化计划分别观测到 17→289→17 与 17→17→17；六个列序的结果均为 17，opens 取 38 或 70，seeks 均为 33。
- `engine.py` 分别在 build、leapfrog、execute 实现建树、求交与回溯，`baseline.py` 另做实际二元物化。对照的是 Leapfrog 的有序游标/树深，和 EmptyHeaded 所述共同键与偏斜现象。计数表示访问工作，未据此推断耗时或任意图的渐近优势。[Leapfrog Triejoin](https://openproceedings.org/2014/conf/icdt/Veldhuizen14.pdf) · [SQLite SELECT](https://www.sqlite.org/lang_select.html)

## 深化方向

现有计数足以回答“换序后多少次”，命中前缀展示成功的键。当学习者追问“这一次从哪个键跳到哪个键，为何最后没交集”时，现有输出无法定位到某个关系游标。可支持限额 seek 明细，记录相关前缀、表名、原键、目标以及到达键或耗尽；在小规模手算例中验证明细与计数一致，并在打开明细前后校验结果完全相同。此项为教学价值扩展，本轮通过范围是已实测的 CLI、逻辑计数和内存整数关系。

