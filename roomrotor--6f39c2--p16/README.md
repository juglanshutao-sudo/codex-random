# RoomRotor · 稳定搭档配对与反证

当两位没配在一起的成员都把对方排在现搭档前面，他们就是一对**阻塞对**。RoomRotor 接受同一组成员的完整严格排序，找出一个没有阻塞对的配对。遇到无解实例，它会输出可复核的删边记录。手头已有分组时，也可直接查出全部阻塞对及双方的具体名次。

## 马上运行

需要 Python 3.9 或更新版本，仅用标准库。在本目录执行：

```sh
python3 roomrotor.py solve examples/two-rotations.json
python3 roomrotor.py audit examples/two-rotations.json examples/candidate.json
python3 roomrotor.py solve examples/no-solution.json > /tmp/roomrotor-proof.json
python3 roomrotor.py verify examples/no-solution.json /tmp/roomrotor-proof.json
```

第一条命令经过两次旋转，输出配对 0–2、1–4、3–6、5–7。第二条检查另一份候选配对并发现五个阻塞对，其中 5 和 7 互列首位，现搭档分别列第 2 和第 5。最后两条生成并复核八人无解证书，共核对 12 步，最终 0、5、7 的表同时为空。可直接比较 [有解证书](evidence/two-rotations.certificate.json)、[无解证书](evidence/no-solution.certificate.json) 与 [候选配对检查结果](evidence/candidate.audit.json)。

## 换成自己的排序

保存 UTF-8 JSON 对象，每个键是一个非空可打印字符串编号，每个值是按偏好从高到低排列的其他成员编号。例如：

```json
{"松":["竹"],"竹":["松"]}
```

人数须为至少 2 的偶数。每人恰好列出全部其他人一次。输入不支持并列、缺项、自配、重复键。候选配对用二元数组列表表示，如 `[["松","竹"]]`，每人须恰好出现一次。文件路径可用 `-` 从标准输入读取，每条命令至多一个标准输入。JSON 标准输入和输出均使用 UTF-8，即使调用方设置不同的终端编码也可通过管道交换。

| 命令 | 正常输出 |
|---|---|
| `solve PROFILE` | `schema=roomrotor/1`、`steps` 和 `status`。有解附 `pairs`，无解附 `empty` |
| `audit PROFILE PAIRS` | `stable` 和 `blocking_pairs`。每条按 `pair` 的成员顺序列出现搭档、互选名次、现搭档名次，第一名记作 1 |
| `verify PROFILE CERT` | `verified=true`、结果和核对步数。请提供生成证书时的原始排序 |
| `census PROFILE` | 列出至多十人的每份完美配对，并给每个不稳定分组一对可复查的阻塞者 |
| `verify-census PROFILE CERT` | 按原始排序检查逐项清单，核对覆盖的分组数和稳定配对数 |

命令执行成功（含有效的无解或不稳定结果）返回 0，输入或证书错误返回 2，原因写入标准错误。多个稳定配对可能同时成立；求解器输出其中一份。相同排序重新排列 JSON 的键仍得到相同输出。

## 怎样核验证书

1. 第一阶段，空闲成员向当前首选提议。接收方删掉自己表中排在提议者后面的所有人，双方同时删除对应关系。之前持有的提议被取代时，该提议者再次成为空闲成员。每条 `proposal` 给出提议双方和准确的被拒列表。
2. 第一阶段结束后，若有人还保留第二选择，取他的次选，再取该次选的末选，如此走到成员第一次重复。只截取重复形成的环。在同一份删边前的表上，每个环成员的次选都删去排在该成员后面的对象，将这些无向边一次删除。每条 `rotation` 给出有序环以及规范排序的删边集合。
3. 在有效的 Irving 规约中，出现空表就证明不存在稳定配对。全部成对的单元素表给出答案。复核器从原排序重建可选边，对每个提议、环的首末关系、边集和终止条件分别检查，最后重新在原排序上查阻塞对。复核器使用独立实现，不调用求解器。

## 逐个分组解释小组为什么无解

八位成员共有 7 × 5 × 3 × 1 = 105 种搭档分组。要给一个不熟悉旋转规约的人说明无解，可列出每一种分组，并为它找出一对双方都更愿意选择对方的成员：

```sh
python3 roomrotor.py census examples/no-solution.json > /tmp/roomrotor-census.json
python3 roomrotor.py verify-census examples/no-solution.json /tmp/roomrotor-census.json
```

第二条命令输出 `matchings_checked=105` 和 `stable_count=0`。逐项清单中的 `pairs` 表示一种分组，`blocker` 为可核查的一对成员；若为 `null`，该分组就是稳定解。核验时，每组都必须是合法、互不重复的分组，总数恰好等于理论分组数，每个阻塞者都满足原始双向严格偏好。对稳定解另遍历全部成员组合。这套核验无需运行 Irving 算法，也无需信任清单生成器的枚举顺序。

[八人无解的完整逐项清单](evidence/no-solution.census.json) 可直接用 `verify-census` 打开。换用 `two-rotations.json` 会得到 105 份分组中的两个稳定解。十人需要 945 份分组，十二人即达 10,395 份；逐项模式限十人，较大组可继续用 `solve` 和 `verify`。紧凑 UTF-8 JSON 计量下，八人无解示例的 Irving 轨迹为 858 字节，逐项清单为 7,652 字节。见 [同输入比较](evidence/proof-comparison.json)。

## 验收与边界

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v
PYTHONDONTWRITEBYTECODE=1 python3 experiment.py
PYTHONDONTWRITEBYTECODE=1 python3 compare_proofs.py
```

验收要求为四人所有 1,296 份排序与完整配对枚举零分歧，以及较大有解、无解、必须旋转的实例通过。四人中 1,248 份有解，48 份无解。六人（种子 0–199）和八人（种子 0–79）也与逐项枚举全部配对一致。测试还破坏证书、输入无效排序和配对，并通过命令行往返中文编号。见 [原始结果](evidence/oracle.json) 和 [迭代记录](ITERATIONS.md)。

本实现用列表和集合保存可解释的轨迹，并不声称达到论文中专门数据结构的二次时间界。完整排序本身占二次数量级的空间。偏好有并列、有人不接受特定搭档或要求多人分组时，问题定义不同。匹配只针对给定排序，无法推断成员实际意愿。

## 需求依据、参考与来源

查阅日期为 2026-12-02。格拉斯哥大学已发布用于读取偏好并判断是否存在稳定匹配的工具，Python matching 也把这种单侧配对单列为接口。这两份文档显示了具体输入、返回结果与开发者接口；没有据此估计用户规模。

| 参考 | 观察到的能力 | 本项目采用的范围或增量 |
|---|---|---|
| [Irving 1985，Journal of Algorithms](https://doi.org/10.1016/0196-6774%2885%2990033-1) | 给出判定存在性并构造匹配的多项式算法，指出偶数成员也可能无解 | 重现两阶段规约，输出可交给另一段程序核验的轨迹；复核并不依赖论文性能结论 |
| [Rob Irving 的 Ada 程序说明](https://www.dcs.gla.ac.uk/research/algorithms/stable/software/Roommates_Ada/READ_ME_Roommates.htm) | 文本输入、第一阶段表、匹配/无解；还支持奇数人数和不完整排序 | 收窄到完整严格偶数实例，新增逐步核验和任意完整分组的全部阻塞对 |
| [matching 的 stable_roommates 函数说明](https://daffidwilde.github.io/matching/docs/reference/stable_roommates.html) | 分解提议、寻找环和删边，并指出还须删除次选接收方的所有劣后对象；无解时算法接口返回不完整匹配 | 明确报告空表和无解，保留删边前的完整环依据，另给可独立验证的结果 |

所有代码、命令行文字、实例和实验脚本为本项目新写。实例来自固定种子的标准库随机排列或手写的小例。没有复制上述软件、论文正文或第三方数据；运行不需下载任何模型、包或外部可执行文件。
