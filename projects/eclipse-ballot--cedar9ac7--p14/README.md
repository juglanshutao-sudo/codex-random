# Eclipse Ballot · 最强路径计票

45 人在五个方案中投票。E 与 C 的直接对决以 21 比 24 落败，为什么 E 还能胜选？E 以 31 票击败 D，D 以 28 票击败 C，这条链的瓶颈为 28。C 返回 E 的最强链只有 24。Eclipse Ballot 从加权选票重建这两个数，给出达到瓶颈的路径，并让另一位读者检验是否存在更强路径。[算例原表](https://en.wikipedia.org/wiki/Schulze_method#Example) · [实跑矩阵](evidence/classic45.txt) · [E/C 证书](evidence/E-C.json)

## 动手复核

在本项目目录使用 Python 3 标准库即可。实际运行环境为 Linux、Python 3.12.14。

```sh
python3 eclipse.py tally examples/classic45.json
python3 eclipse.py prove examples/classic45.json E C > /tmp/eclipse-E-C.json
python3 eclipse.py check examples/classic45.json /tmp/eclipse-E-C.json
python3 eclipse.py ledger examples/workshop.json Museum Workshop
```

第一条得到赢家 E，逐层移除不败者的次序为 E / A / C / B / D。第二条生成两方向证书。第三条重读原票，返回 `verified E C forward`。第四条追查 Museum 与 Workshop 的原始票数，正向 5、反向 8、无严格偏好 7。贡献正向的第 2 组票填写了 Museum > Library 和 Library > Workshop，传递性给出了 Museum > Workshop。[逐票来源](evidence/workshop-ledger.json)

| 入口 | 输出 |
|---|---|
| `tally PROFILE [--json]` | 候选顺序、总权重、计票政策、两两严格偏好、正胜边、最强路径的三张矩阵及不败层。文本表以制表符分隔；程序请读 JSON。 |
| `prove PROFILE A B` | A→B 与 B→A 各一条路径、各段权重、路径强度和一个割，另附双向比较结论。 |
| `check PROFILE PROOF` | 从选票重建正胜边，检查路径、割、两方向、结论和选票指纹。成功返回 0，非法输入或证书返回 2 并给出原因。 |
| `ledger PROFILE A B` | JSON 按输入顺序标明每一票组的权重、方向及依据；`forward`、`reverse`、`none` 三项之和等于总票重。 |

## 填写选票

```json
{
  "candidates": ["A", "B", "C", "D"],
  "unranked": "last",
  "ballots": [
    {"weight": 3, "ranks": [["A", "B"], ["C"]]},
    {"weight": 1, "listed": ["A", "B", "C"], "pairs": [["A", "B"]]}
  ]
}
```

每票权重为正整数，金额式小数和布尔值会被拒绝。候选名区分大小写，可用中文；须是唯一、可打印、首尾无空白的非空字符串。没有任何选票时全部候选并列不败。

* `ranks` 从第一层排到最后一层。第一票表达 A=B>C；并列双方都没有该组的严格偏好票。空的 `ranks: []` 表示整组空白票，内部空层或重复候选会报错。
* `pairs` 每一对给出「前者严格优于后者」。接受传递推论；遇到有向环、未知名或自比较会报错。可选的 `listed` 声明含孤立点在内的全部已列名，并须包含每条边的两端。省略 `listed` 时，全部边端点构成已列名。第二票的 C 与 A、B 均不可比。
* `last` 让每个已列候选胜过每个未列候选，未列者相互并列最后。`abstain` 对涉及未列者的比较弃权。两种规则中，已列但在偏序中不可比的两人都互不得票。单组只允许一种表达。重复 JSON 成员名会被拒绝。

公开账本可以像 [九票例题](examples/paper9.json) 那样按相同选票合并权重；未收集个人身份。命令 `tally examples/paper9.json` 输出 B 和 D 两位不败者，与 Schulze 论文附录 5 的可能赢家集合一致。论文讨论进一步的随机决胜，本工具将并列留给使用者。[Schulze 原文，附录 5](https://lists.nongnu.org/archive/html/demexp-dev/2003-09/pdfte6xCA0eUd.pdf)

## 证书如何证明最优

令 d(A,B) 是严格偏好 A 胜 B 的总票重。仅当 d(A,B)>d(B,A) 时保留 A→B，取 d(A,B) 为边权，其余记零。路径强度为最小边权，p(A,B) 是最大可达强度，无正路径时为零。中间候选依次进入 Floyd 的 max–min 动态规划，时间 O(n³)、矩阵空间 O(n²)。候选 A 胜 B 当且仅当 p(A,B)>p(B,A)；表中每层取剩余候选中无人严格击败者。同层名单及证书同长度路径的搜索顺序沿用输入顺序。跨层候选的具体双边关系应以两方向 p 值判定。

以 E→C 为例，证书的 `path` 是 E,D,C，`edge_strengths` 为 31,28，证明强度至少为 28。其 `source_side` 是 D,E。从该集合向其余候选的每条边都至多 28，所以**任何**离开这个集合到达 C 的路径都至多 28。反向证书同理锁定 24。无正路径时输出空路径和跨边权重均为零的割。核验证书只需要检查原始两两计票和这些局部条件，无需再运行 Floyd。SHA256 指纹绑定排序后的 JSON 对象键、保留数组顺序，是选票内容校验值，不承担身份认证。

## 公开决议对拍

Debian 2021 年第 003 号决议公布了 208 张票的排名码与两两票表。项目从公开计票单的 208 行提取了 20 种排名码及其频数，保留聚合数字。前两项方案有 107 票偏好第一项、82 票偏好第二项。剩下 19 票中，16 票将两项并列，3 票未列两项、按规则并列末位。六个非对角元素全部复现。该对照覆盖偏好矩阵与本次不败者；Debian 同时执行的法定人数及超级多数程序在此工具范围之外。[官方票表](https://www.debian.org/vote/2021/vote_003.en.html) · [官方原始计票单](https://www.debian.org/vote/2021/vote_003_tally.txt) · [聚合频数](evidence/debian_histogram.tsv)

```sh
python3 evidence/debian_replay.py
python3 eclipse.py ledger examples/debian2021.json 'Set maximum' 'Allow extension'
# 已本地取得官方原始计票单时，同时核对全部频数
python3 evidence/debian_replay.py --tally-sheet /path/to/vote_003_tally.txt
```

## 开发证据与复现

| 阶段 | 实际问题与结果 |
|---|---|
| V0 | 三人百票的直接输家能否给出双边可核查的解释？穷举所有简单路径及严格阈值割，得到 65 对 60。[可执行试验](evidence/v0.py) · [输出](evidence/v0.txt) |
| V1 | 冻结提交 `e0faee6f`，核心 SHA256 `3a2a058dd953af0d323883dedabb7064d4ec9eceb8a5af113909e4c787970417`。完成矩阵、所有不败者与双向证书；冻结的 A/B 示例重开通过。[证书](evidence/A-B.json) |
| V2 | P13 找到反例。V1 用边端点推断已列名，会把明确参与但无边的 C 误作未列。增加 `listed` 并验证边端点与重复名，修复版本 `e70b14909730a35e993fce2f0bd9c36a20cde6899f0ef36122776c99900c4032`。P13 复测 last、abstain、旧格式及三个非法输入。[反例](examples/isolate.json) · [修复输出](evidence/v2-listed.txt) |
| V3 | V1 的矩阵只展示总数。新增逐票来源，把明示偏好、传递偏好、并列、不可比和未列规则区分开；用 Debian 真实决议对照全部六个数，独审人另核对六个方向各 20 行。发布核心 SHA256 `dde47194f60c0e54f86090a489f2fb05a90763e6e581c1f3447e12000eb67413`。[复现输出](evidence/debian_replay.txt) · [逐票记录](evidence/debian-ledger.json) · [独立评审](reviews/p13.md) |

```sh
python3 -m unittest -v
python3 reference_check.py
python3 evidence/v0.py
python3 evidence/debian_replay.py
```

独立参照算法逐一枚举偏序的**所有线性扩展**，取其中共有的有向比较，然后穷举每条简单路径求瓶颈真值。遍历三人六种完整排序的权重 0–2，共 729 个配置；另比较 320 个固定种子混合偏序与并列实例，覆盖两种省略规则、大整数权重，并检验全部候选对的双向证书。正式例题另比对五人最强路径全矩阵及九票原始矩阵。该指数真值程序只为小图验算。生产计票器在内存中处理单席偏好，适用于可容纳在内存中的候选表和票组。未进行大规模选举服务压测。[独立程序](reference_check.py) · [对拍结果](evidence/reference.txt)

负责人 /root/p14；独立审查 /root/p13；登记提交 9f11beb，G 类。需求、三份实读参照、预验收和边界见 [立项说明](evidence/brief.md)。本目录代码、原创示例和说明采用 MIT 许可。[许可证](LICENSE) 外部论文与站点保留各自权利；历史例题与 Debian 表中仅使用用于计算的事实数字。
