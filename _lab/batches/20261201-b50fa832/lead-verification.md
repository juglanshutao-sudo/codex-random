# 主智能体复核记录

以下跑在从相应 Git 提交单独解出的项目根目录。它们是集成复核；独立评审各自另存有任务身份、代码提交和原始复核输出的报告。

| 槽位 | 被测提交 | 命令与观察 |
|---|---|---|
| P01 | 31626ce | Python（项目依赖环境）-B -m unittest discover -s tests -q，11 项通过。 |
| P02 | 99a2949 | python3 -B -m unittest discover -s tests -q，9 项通过；实际运行示例命令解析 1898-11-10 National Tribune METS，得到 8 个版位、32 个文件引用，导出 HTML 可查。 |
| P03 | 3e89b39 | python3 -B -m unittest -q，12 项通过；python3 -B spike/probe.py 复核 5,305 帧的 PCM 指纹及被改动的右声道第 17 本地帧。 |
| P05 | 05b2726 | python3 -B -m unittest -q，12 项通过；python3 -B verify.py 核对 105,968 条记录、15,328 个完整分组并重演 43 条求值轨迹。打开检查了 evidence/atlas.png。 |
| P06 | 05b2726 | python3 -B -m unittest -q，11 项通过；python3 -B oracle.py 穷举 2-of-4，并核对 126 组有限总体比较。 |
| P07 | d79daac | python3 -B -m unittest -q，7 项通过；python3 -B spike.py 核验 834 个可行域界值，0 项不合。打开检查了 results/identification.png。 |
| P08 | cba65ac | python3 -B -m unittest -q，12 项通过，覆盖同优先级边界及官方优先级表。 |

共同的 Linux / CPython 环境和启动条件见 start.md。最终复验单独绑定修订后的代码版。
