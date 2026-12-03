# 从器型共存矩阵恢复相对年代

**同为零缺口，两条序列仍可能相差八个年代关系误差。** 这个本地研究工具枚举小型二值器型表的每一个最佳排序，保留互为逆序以外的全部同分方案。可导入 2–8 个组合、1–128 种器型，用外部已知的先后关系定向，或在模拟中单独评价与真序的偏离。

![320 次配对模拟中两种估计方法的胜平负](evidence/v1/study/comparison.png)

## 开始分析

Python 3.10+。命令在项目目录运行。只向终端打印 JSON 时仅需 Python 标准库。导出图表和完整研究时先安装 Matplotlib；本次使用 3.10.8，安装后所有运行均可离线完成。

```bash
python seriate.py solve examples/chain.csv --anchor Mica Ochre
python -m pip install -r requirements.txt
python seriate.py solve examples/compiegne.csv --anchor S-KU S-VA --truth examples/compiegne-truth.json --out run-compiegne
python seriate.py simulate --seed 14 --width short --fn 0.18 --fp 0 --out run-seed14
python seriate.py study --out run-study
python verify.py
```

每个输出目录须是新路径。第一条命令在 Mica 早于 Ochre 的外部条件下给出 Mica → Fern → North → Ochre。将自己的 UTF-8 CSV 放在同一位置即可替换样例。首列是唯一的组合标识，其后列均为唯一器型。每格须填 0 或 1；未观测时须先决定取舍并记录，空值会触发错误。避免用顺序编号作为匿名标识，平局时标识字典序会影响所交付的代表解。

| 文件 | 怎样读 |
|---|---|
| result.json | minimum_gaps 最小内部缺口，classes 为折叠反向后的全部最优类数。representative 与 baseline 各一条确定性次序。给出外部真序才输出 Kendall 误差。 |
| candidates.csv | 每行一个最优反向类，按指定锚点定向，未定向则按标识规范化。 |
| pairs.csv | 在 orders 条顺序中，有几条把 first 放在 second 之前。给出锚点时每个类只取其满足锚点的方向。未给锚点时每个类取两个方向。 |
| matrix.csv / matrix.png | 归档观测及输入与最优代表的矩阵对照。绿色是记录到，空格是缺失，叉是两次出现之间的缺口。超过 16 列自动分页，完整标签在 CSV 中。 |
| scenario.json | 模拟的种子、翻转率及连续存在区间（零起始，含末端）。study 的 trials.jsonl 每行含两种估计、真序、输入编号及其位掩码，bit 0 对应第一器型。 |

## 证据

在 7 组合、12 器型、每种条件 40 个固定种子的实验里，完整短延续组中，精确法与 Jaccard 基线的平均反向折叠 Kendall 距离分别为 1.075 和 1.225。两者各胜 3 次，另有 34 次平局。两种翻转同时存在时，短延续组的平均距离变为 3.275 和 4.550，真序仅在 14/40 次属于最优解。长延续同时翻转组为 3.325 和 4.200，真序在 13/40 次属于最优解。八种条件、全部反例和未压缩为结论的逐例顺序均有保留。[八组原始汇总](evidence/v1/study/summary.csv) · [320 条记录](evidence/v1/study/trials.jsonl)

**反例。** 短延续、漏报率 0.18、误报率 0、种子 14 时，两法都达到零缺口，却分别有 10 和 2 个成对关系误差（21 对中取正反两方向的较小值）。12 个不同的最优反向类里没有真序。该案例说明观测模型也会偏离真实延续区间。[矩阵、候选与参数](evidence/v1/study/counterexample/)

**真实资料。** Compiègne 的五期陶器表二值化后前三期完全相同。外部指定第一期早于第五期时，12 个最优反向类仍保留；十对中四对方向一致，六对可变。代表解和基线均有两个成对错误，已发表顺序也属最优。此例演示汇总表中强度差异被二值化抹去的代价。[材料说明及文献](examples/SOURCES.md) · [实际分析](evidence/v1/compiegne/)

![Compiègne 五期排序前后的观测状态](evidence/v1/compiegne/matrix.png)

## 方法与适用范围

精确法逐列累加第一次到最后一次出现之间的空位。反向排序分数相同，行的字典序只在平局中选择代表。通过计算每个内部切分两侧共同具有的器型数，可以在枚举每个排列时复用子集的分数。再减去所有非空器型的出现次数减一之和，即得内部缺口。独立逐列扫描程序覆盖了手造及随机小矩阵。

基线从 Jaccard 相似度最高的一对组合开始，每次在链两端选一个相似度最高的新邻居，平局选规范化后字典序最小的新链。外部评价对两法都用 min(d, K−d)，其中 d 为相异的成对关系数，K 为组合对数。K=21 时距离范围是 0–10。两法都不能从器型表决定时间方向；锚点须来自独立信息。同分解支持计数未附带后验概率解释。

模拟只生成单个连续器型区间和独立的格点误差。气候、区域分工、再沉积、采样力度和共相关的误报可能改变结果。插入年份、将两个社区硬排一条线或将模拟胜率外推到出土遗址均超出这个设计。[预注册协议](docs/protocol.md) · [参照与取舍](docs/references.md) · [阶段与复现](docs/iterations.md)

原创程序使用 [MIT 许可](LICENSE)。真实事实表的原始发表、提供方和重建规则见 [来源说明](examples/SOURCES.md)。

## 独立审查后的修正与追加分析

V2 遵照预注册顺序导出首个基线胜例（短延续、无扰动、种子 9），另留首个带扰动的胜例（种子 14），同时重新运行全部 320 例。[两个反例及原始数据](evidence/v2/study/)

V3 将先验锚点与最低缺口的可行顺序相交，推荐在最坏情况下仍能排除最多候选的下一项独立年代比较。运行 `python next_pair.py examples/compiegne.csv --before S-KU S-VA`。12 个剩余有向顺序可被 S-BO 与 S-EM 的先后关系分成 6 和 6。重复 --before 可继续加入实际证据。结果是条件候选数量，不能当成年代概率。若已知关系与所有最优解冲突，将显式返回矛盾状态。[比较表](evidence/v3/next-pair.json)
