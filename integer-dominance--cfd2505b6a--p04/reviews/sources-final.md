# P04 · 研究评审 A · 最终复验

任务 20261202-cfd2505b6a，项目 integer-dominance--cfd2505b6a--p04，冻结提交 84f6383747454cd458a292d1b4158e2b5140a06b。独立评审者 research_sources，未参与实现。2026-12-03，Linux x86_64，Python 3.12.14、SciPy 1.17.0。在 /tmp 用 git ls-tree 和 git show 提取冻结树后运行。

## 参照与模型边界

复用第一轮核查的 NSDI 2011 第 4 节：Algorithm 1 先选主导份额最低者，再验容量，失败即 return。新入口以同一规格提供 stop 和 skip。`python review_cases.py` 在容量 (6,6)、A=(1,1)、B=(1,2) 的反例分别停在 (3,1)、(4,1)，并重放非整倍细分两次最低份额下降 2/273、1/156。DRF 文献的连续公平属性与该整数单池网格数据有明确分界。YARN 的逐维装入 API 与 Tetris 的真实机器多资源打包仅作实现参照。[DRF 算法原文](https://www.usenix.org/legacy/event/nsdi11/tech/full_papers/Ghodsi.pdf) · [YARN API](https://hadoop.apache.org/docs/stable/hadoop-yarn/hadoop-yarn-common/apidocs/org/apache/hadoop/yarn/util/resource/DominantResourceCalculator.html) · [Tetris 作者页](https://www.microsoft.com/en-us/research/publication/multi-resource-packing-for-cluster-schedulers/)

V3 的两目标是最低主导份额 F 和累计授予的原任务等价数 W。V1 的词典序向量还看较高份额。文稿明确说明选择哪一个公平目标，单池所有比较都共享容量和规格。全局前沿允许预留，条件前沿保留最后一方到齐之前的不可撤销授予。因此在 `late` 中可以比较两种信息条件的可行上限，并未声称任一在线规则可达上限。

## 精确反例与运行结果

`python frontier.py --case bend --floor 7/24` 得三点。独立枚举非负整对满足 i+7j≤24、2i+5j≤18；从 F=min(i/9,7j/24)、W=i+j 筛掉两项不优且至少一项严格差的点，剩 (9,0)、(6,1)、(4,2)。门槛 F≥7/24 时最多七件。取权重 1/4，最高公平与件数分别为 4/9 和 9，依 README 归一化计算，端点各为 3/4，中点为 287/384，相差 1/384。总分关于权重是直线，中点在 λ=0、1 各劣于对应端点，在两端直线交点 λ=1/4 也严格落后，故不存在单一线性权重支持它。若能找到一个允许的 λ 使中点最高，主结论就会被推翻。

`python frontier.py --case late --floor 1/2` 得全局七件、条件不可达，已承诺 (2,0) 占满 CPU。运行 `python frontier_study.py --out /tmp/rsacfd/frontierfinal` 得十个案例 236 个整数点，另验证固定种子 619 的 120 个小池。重生成的 attainable.csv 和 frontiers.json 经 cmp 与冻结树逐字节相同。

**判定**　原论文受阻行为、两种整数公平定义、非支配和硬门槛对照通过。结论限于两租户、两个资源、等价件数和不可撤销授予，不支持对吞吐速率、机器间碎片或长期群体偏向作推断。
