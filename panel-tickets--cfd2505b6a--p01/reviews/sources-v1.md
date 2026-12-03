# P01 · 独立研究评审 A · 第一轮

任务 20261202-cfd2505b6a，项目 panel-tickets，冻结提交 322bbcee4b90b4533427a64940c73ec5be588d5f。评审者 research_sources，未参与实现。2026-12-02，Linux x86_64，Python 3.12.14。从 git ls-tree 列出冻结树，再用 git show 提取各文件至独立临时目录。以下命令在该目录执行。

## 原文和问题

查阅 NeurIPS 原文第 2 页及第 2、4 节。文章允许在可重复的等概率委员会名单上抽取一个编号，也明确指出小票册可以暂时排除本来能进入某个合格团的成员。原文比较的是可自由赋权的最优公平分布与固定 m 张票的损失。项目的“委员会等概率”仅给每种可行团一票，并非该连续最优上限。README 未将两者混为一谈。逐人条件机会的定义与 Nature 原文的 volunteer pool 一致。Nature 对十个真实面板比较 LEXIMIN 与 LEGACY。项目测试合成配对图，四种机制共用同一配额。另核实复现库的数据、分布、参照输出目录和基金会文档中的列生成与多轮词典序步骤。[NeurIPS 2021 原文](https://proceedings.neurips.cc/paper/2021/file/d7b431b1a0cc5f032399870ff4710743-Paper.pdf) · [Nature 原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8387237/) · [复现库](https://github.com/pgoelz/citizensassemblies-replication) · [基金会算法](https://sortitionfoundation.github.io/sortition-algorithms/walkthrough/)

## 数值和模型核验

执行 `python panel.py` 与 `python panel.py examples/crossing.json -b 3`。三个团 AB、AD、BC 的等权选择让 C 与 D 各得 1/3；两张票取 AD、BC，各人均为 1/2；三张票最低又降为 1/3。与最坏个人的席位数上界 ⌊2B/4⌋ 相符。`python verify.py examples/crossing.json evidence/two-tickets.json` 检查了全部 9 个有序票串。`python panel.py examples/excluded.json --json` 给出结构性零 C，最小值 0。`python panel.py examples/impossible.json` 给出不可抽的可行集。阅读 audit、repair 和 feasible 的输入与评分，全部以合格委员会为共同支持集，二级平方和目标不等同连续 Leximin。可证伪条件为任一证书命中禁配额或出现超过总席位上界的最低频数。

## 要求澄清

案例表后写“以名册中的志愿者为分母”。同一名册有 4 人，但 C 的机会可为 1/3 或 1/2。名册界定目标人群，具体个人的分母是均匀抽签可能出现的票号数 B，或等权可行团数 M。建议修正这一处，并在零值诊断处明确查看 `optimal.minimum` 的数值和 `optimal.least` 的名单。四人小案例、机制间比较和不同张数的复制论证通过研究核验。
