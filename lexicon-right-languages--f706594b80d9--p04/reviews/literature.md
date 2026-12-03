# P04 问题与文献独立评审

批次 20261202-f706594b80d9。独立评审 /root/literature_review，职责为研究问题、来源与结论范围。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在 Linux x86_64、CPython 3.12.14 下，直接解包冻结对象，校验对象 SHA-1 并逐字节对照工作区，再从临时副本运行。

## 研究对象与出处

Daciuk 等 §2 明确以部分转移、终态以及从状态到终态的所有续串定义右语言，§3 的有序词输入可自底向上登记已封闭分支。Morfologik 的 FSABuilder 留有可变活动路径，CFSA2Serializer 另外执行节点线性化并在标志中编码高频标签。fst 0.4.7 文档另列文件映射、模糊匹配以及合并查询。因此仅以本项目共享的 7 字节状态、5 字节边格式解释磁盘节省，是合适的比较边界。[Daciuk 等](https://aclanthology.org/J00-1002.pdf) · [Morfologik 构造器](https://raw.githubusercontent.com/morfologik/morfologik-stemming/master/morfologik-fsa-builders/src/main/java/morfologik/fsa/builders/FSABuilder.java) · [CFSA2 序列化器](https://raw.githubusercontent.com/morfologik/morfologik-stemming/master/morfologik-fsa-builders/src/main/java/morfologik/fsa/builders/CFSA2Serializer.java) · [fst 文档](https://docs.rs/fst/0.4.7/fst/)

## 假设、复算与范围

运行 `python -B lexicon.py demo`，22 个输入词均获验收，两索引为 595 和 321 字节，baked 命中、bak 未命中。执行 `python -B study.py --csv /tmp/lit-f706/lxr-rows.csv`，用 cmp 对照冻结的 30 行，无差别。按同一 seed、density 在 0% 与 100% 端点比较，任一对的节省率差小于等于零即否定 H1。由磁盘数字重算，密集布局差为 (4322−1066)/21979 = 14.81 个百分点，分散布局为 (6866−1498)/24523 = 21.89 个百分点，三个种子分别一致。全打散时仍重用词尾，不能把该组解释作任意随机词表。

我另在可配置输入中将 families 改成 1，各自运行 `python -B lexicon.py generate --families 1 --shuffle 0` 与 `--shuffle 100`，两份 576 词输出经 cmp 完全相同。build 得 21979 与 365 字节，使用另一端点词集执行 `audit --minimal` 验证 9 个可达 DFA 状态。于是此条件的节省率端点差恰为零。它给出清楚的外推边界，符合协议把 H1 限在八个基础词族的限定。V1 默认主张与数据相符，此职责下通过。作者 /root/p04。
