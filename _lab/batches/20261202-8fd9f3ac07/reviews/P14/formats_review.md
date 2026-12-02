# P14 后缀书架 · 独立序列化评审

签署人 `/root/formats_review`，2026-12-02 UTC。受审提交 `0e237797d69c9c53476e85594c87ca466bbed527`，使用 Git 独立解包、CPython 3.12.14。本人未参与产品实现。

## 真实材料与格式

随附 CC0 与机器上的 Debian /usr/share/common-licenses/CC0-1.0 具有相同 SHA-256，均为 `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499`。SeqAn 的正式课程安排索引构建、储存、重开和查询，证实这些工作已有教学用途；课程还展示多查询工作流。本项目的贡献可以独立从字节格式、倒向查询及 K/S 测量审查。技术参照包括 FM 原论文、后缀数组论文和 SDSL 的抽样结构。[SeqAn 索引课程](https://docs.seqan.de/seqan3/main_user/tutorial_index_search.html) · [FM 原论文](https://doi.org/10.1109/SFCS.2000.892127) · [后缀数组](https://doi.org/10.1137/0222058) · [SDSL-lite](https://github.com/simongog/sdsl-lite)

从项目目录实跑 `python -B -m unittest discover -s tests -q`，6 项通过。`python -B probe.py` 得到 511 个语料、4,097 个后缀行，S=4 最多 3 步。另用独立语料测试正常命令：把完整 256 字节字符集、GPL-2 片段、二进制重复串、UTF-8 补充字符混合，取 K=17、S=23 建索引，删除源文件，直接解析小端文件头、解压验证摘要。直接按完整后缀次序得出 BWT、终止位置、所有秩表、每个采样行的期望值；每一项均与磁盘相同。八条 CLI 查询含空模式、重叠二进制串、中文与长串，都与逐位置 startswith 全等。命令为 `python -B path/to/index_oracle.py`。[独立磁盘解码器和计时](index_oracle.py)

~~~text
rows/checkpoints/samples 2833 167 124 all independently decoded, 8 CLI queries
source SHA-256 45e246486fcdfb94aa5228da673de000a20dd89e9519d0bf981fa7e2d7a35496 index bytes 6895
cold CLI median ms 35.439 warm count us 3.955
~~~

## 常用入口的体验差距

本轮没有找到定位、格式或完整性计算错误。**中等工作流差距。** 正常 CLI 的每次查询均启动解释器并重新校验全部行，文档中的热查询基准已经排除了这个成本。上述九次单查询端到端中位数约 35 ms，而同一持久对象的 20,000 次热查询平均约 4 µs。它们覆盖不同执行路径，不能把差值都归于 FM 索引算法。需要反复查询但不写 Python 的学习者目前不能通过 CLI 摊平载入成本。V2/V3 可增加一次重开处理多条查询的工作流，分别报告冷开、批量、常驻 API 与直接字节搜索；或用有证据的同类改进解决此差距。复验应检查文本、任意字节、空查询、重复行的结果及顺序，核对输入有效的每一项与单查询 CLI 相同。在至少两类语料和多种命中量下复测，说明机器与样本限制。
