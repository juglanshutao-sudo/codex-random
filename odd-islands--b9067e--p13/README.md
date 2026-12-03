# 奇数孤岛 · 一般图配对证书

活动里每个人最多选一位搭档。给出愿意互相配合的姓名对，程序列出一份人数最多的配对名单，并用具体的人名解释还会有几人落单。

## 用 13 人的社团活动试一次

在本目录运行，依赖 Python 3.9 或更新版，只用标准库，无安装步骤。

```sh
python3 odd_islands.py solve examples/club.json > club-proof.json
python3 odd_islands.py explain examples/club.json club-proof.json
python3 odd_islands.py verify examples/club.json club-proof.json
```

这份自制名单最多配 **5 对**，其中有一对可以直接组队，另有一人没有兼容边。暂时从关系图拿开小林，会出现四个奇数组。每个奇数组内部配完至少余一人，小林最多接应其中一组，所以无论如何换搭档，至少三人落单。算出的五对恰好用上其余十人。障碍集是证明步骤，活动安排中小林照常参加。[完整实名单与解释](evidence/club.txt) · [可交给复核者的证书](evidence/club.certificate.json)

## 我能参加一份最优名单吗？

社团示例里阿青和小禾都碰巧落单。可以对每一位单独提问，其他人仍尽量多配。下面的命令只需要原图和已有证书，无需再次求最大配对。

```sh
python3 odd_islands.py cover examples/club.json evidence/club.certificate.json 阿青 > aqing.json
python3 odd_islands.py verify-cover examples/club.json aqing.json 阿青
python3 odd_islands.py cover examples/club.json evidence/club.certificate.json 小禾 > xiaohe.json
python3 odd_islands.py verify-cover examples/club.json xiaohe.json 小禾
```

| 提问者 | 离线复验结果 | 依据 |
|---|---|---|
| 阿青 | `covered`，搭档南风，仍有 5 对 | 原名单中南风与木木组队，改配阿青后落单者变为木木。其余四对及奇分量上界均可复验。[完整个人证书](evidence/club.cover-aqing.json) |
| 小禾 | `isolated`，搭档为 `null` | 原图没有任何兼容边连到小禾，因此所有配对名单都会让小禾落单。[完整个人证书](evidence/club.cover-xiaohe.json) |

`verify-cover` 将姓名、结论与原图一并核对。对于 `covered`，它验证整份最优配对及指定人的搭档。对于 `isolated`，它另查该人在原图中的邻接表为空。若姓名以连字符开头，在姓名前加 `--`；含空格的姓名用 shell 引号括起。个人证书中的 `certificate` 具有普通配对证书的完整格式。

这个问题只指定一个参与者。已在最优名单上的人可沿用原证书；对有邻居的落单者，任取一位邻居都必然已有搭档，否则这两人直接加入就能增加一对。把邻居改配给提问者，配对数及原有上界都保持，故每一位有邻居的人都能出现在某份最优名单上。分别为多人生成的名单可能互不兼容。

## 导入自己的关系

```json
{"vertices":["余宁","小秋","何川","小白"],"edges":[["余宁","小秋"],["小秋","何川"],["何川","余宁"]]}
```

`vertices` 列出所有人，包括无边的人。姓名是唯一的、非全空白的可显示字符串，比较时保留大小写、空格和 Unicode 码点。每条边代表双向兼容。两条方向相反的重复边、自环、重名、未知端点、未知字段、重复 JSON 键和非数组字段会提示错误。人名在中文说明中以单行 JSON 数组呈现，姓名中的顿号、引号、反斜杠和换行分隔符均可还原；空名单显示为 `[]`。可输入空图。程序按姓名排序，同一组边调换行序时结果一致。最优名单可能有多份。退出码 0 表示成功，2 表示命令、输入或证书有误，错误写入标准错误流。

把图和证书一同交给复核者。证书含格式版本、实际配对、未配对姓名、障碍点 X，以及删去 X 后每个连通分量的人员和奇偶。`verify` 单独读取输入图，不调用求解器。它核对配对边及端点互斥性、名单、每个分量与奇偶，再核对 **2 × 配对数 = 总人数 + 障碍点数 − 奇分量数**。换配对或重排证书只要仍满足同一组条件就可以通过。证书核验针对随附关系图；录入时应由组织者核实这些边。

## 样例和复验

| 输入 | 来源和用途 | 结果 |
|---|---|---|
| [社团工作坊](examples/club.json) | 自制演示，含三个三角形、一个双人组、一位孤立参与者 | 5 对，障碍集为小林 |
| [佛罗伦萨家族](examples/florence.json) | NetworkX 收录的历史家族关系，15 个家族、20 条关系。此处按已有关系挑不重叠的家族对 | [7 对的证书](evidence/florence.certificate.json) |
| [嵌套奇圈](examples/nested.json) | 自制回归图，顶点号与排序下标相同。搜索先收缩 0、1、3，再并入 2、4 | 3 对，所有人都配上 |

```sh
python3 odd_islands.py verify examples/florence.json evidence/florence.certificate.json
python3 -B tests/v0.py
python3 -B tests/check_all.py
python3 -B tests/participant.py
python3 -B tests/measure.py
```

[V0 输出](evidence/v0.txt) · [33,868 个小图和反例实测](evidence/checks.txt) · [5,405 个个人问题及姓名显示复验](evidence/participant.txt) · [计时与条件](evidence/timing.txt) · [阶段日志](JOURNAL.md)

## 算法与适用范围

求解器从未配对点建交替树。遇到树中两个外层点相邻时，沿匹配边及前驱找到公共基点，收缩夹在其中的奇圈，重写圈内前驱。连到另一未配对点就沿原图边翻转路径。若空障碍集已经给出精确上界，直接出证。否则，对每个当前已配对顶点尝试删点再求解；最优数保持的点与当前未配对点合起来构成 D。将 D 的外部邻居取为 X，这是 Gallai–Edmonds 分解给出的障碍集。

一次普通求解的最坏时间为 O(n³)，含删点取证为 O(n⁴)，存储原图及搜索工作区为 O(n+m)。检查只需遍历图和证书并排序名单。用含 160 人、6,399 条边的构造完全二分图测得求解与出证中位时间约 0.20 秒，环境为 CPython 3.12.14、x86_64，三次原始数据见上。该输入迫使程序求非空障碍集，未覆盖密集嵌套奇圈的极端开销。本工具处理无权、无向简单图，每个人至多参与一对；意愿打分、轮换公平和多人桌次需另建模型。

## 参照与需求边界

2026-12-02 通过公开文档核对以下内容。文档直接展示的是算法和开发接口。将证书翻译成组织者可以逐个核对的姓名，是本项目对使用场景的设计判断，未做用户访谈。

- Boost.Graph 提供求最大匹配、记录 mate map 及 checked 入口。这里也在出证前核验结果，并能把证书单独交给别人复查；Boost 给出更高效的复杂度界及图容器接口。[Maximum Cardinality Matching](https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/network_flow/maximum_matching.html)
- JGraphT 的 DenseEdmonds 接口处理非二分图，说明启发式初始解与近线性单轮搜索。这里用同一无权目标，并用可读的前驱和基点实现收花；当前从空匹配开始，稠密大图性能尚不能类比该库。[DenseEdmondsMaximumCardinalityMatching](https://jgrapht.org/javadoc/org.jgrapht.core/org/jgrapht/alg/matching/DenseEdmondsMaximumCardinalityMatching.html)
- ETH Zürich 讲义第 3.4 节定理 3.25 用删点后奇分量数给出 Tutte–Berge 等式。这里把每一个分量写入证书并从原图重算；讲义进一步说明从交替森林直接取证，当前实现以重复删点换取简单性。[Network & Integer Optimization](https://ethz.ch/content/dam/ethz/special-interest/math/operations-research/ifor-dam/documents/Zenklusen/script_netIntOpt/script_netIntOpt.pdf)

本批检索记录的近邻包含结构秩估计（二分图）和稳定伴侣（有偏好序）。这里的输入允许同一人群形成奇圈，输出是一般图的最大配对数及其组合上界。佛罗伦萨例的关系数据按 NetworkX 公开列表转录，原页面引 Breiger 与 Pattison (1986)。数据来源的 BSD-3-Clause 许可见本地副本。其他样例、程序、演示和说明为本项目制作，采用 MIT 许可。[NetworkX 家族关系记录](https://networkx.org/documentation/stable/_modules/networkx/generators/social.html#florentine_families_graph) · [许可](LICENSE.txt)
