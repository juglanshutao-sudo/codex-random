# Omega Marking Tree · 无界网覆盖树

一条生产线每批补入两单位原料，每件成品消耗三单位原料。原料和成品能否同时达到 4 和 2？在 `examples/pipeline.json` 中答案为 **可以**。从零库存连续补料五次，再装配两次，最终库存正好是 `[4, 2]`。同一份覆盖树还能判断任意有限门槛，以及哪些库所可以无限累积。

## 运行与交接

在项目根目录运行，使用 Python 3.9+ 标准库。Windows、macOS 和 Linux 可直接使用两条 Python 命令；完整演示脚本使用 POSIX shell。

```sh
python3 omega.py examples/pipeline.json --export tree.json
python3 check.py examples/pipeline.json tree.json
sh demo.sh
```

第一条命令打印带边、节点编号、加速前标识、比较祖先及重复闭合位置的树，随后列出每个目标及库所。第二条命令独立读入原模型和证书，验证所有声明并打印 JSON 检查记录。双方应持有同一份模型。可直接检查随附证书：

```sh
python3 check.py examples/pipeline.json evidence/pipeline.certificate.json
```

## 用交接的树查询新目标

从 [单次投递](examples/send.json) 开始，只给一个符号节点，却允许具体搜索保存两个状态。根节点还留着未展开的 send 边。独立的实际射击从 [1,0] 到 [0,1]，因此后一目标已证可覆盖；[9,9] 仍待查。

```sh
python3 omega.py examples/send.json --nodes 1 --witness-states 2 --export saved.json
python3 omega.py examples/send.json --reuse saved.json --targets examples/send-new-targets.json --witness-states 0 --export new.json
python3 check.py examples/send.json new.json --targets examples/send-new-targets.json
```

第二步先按原模型（含原目标）核实旧证书的所有边、祖先、加速、缺边及现有轨迹，再沿用同一节点表与预算。新目标文件是按原库所顺序排列的向量数组，可以为空或包含重复目标。初态和旧轨迹的有限终态仍可作为证据；设置正的具体预算还会寻找新轨迹。输出证书与替换目标后的模型摘要绑定，交接给核验方时附上新目标文件。要把新证书当作下一轮的种子，使用将 `targets` 更新为本轮目标数组的模型。完整树查不到的目标可判不可覆盖，部分树查不到则给出 unknown。重新查询会复核旧加速证明，不会扩展旧树，因此不接受新节点预算。[原部分树](evidence/v3/partial.json) · [六个新目标的结果](evidence/v3/requeried.txt) · [回执](evidence/v3/receipt.json)

## 编写模型

JSON 的 `places` 决定所有向量的坐标顺序。每条变迁需完整给出 `pre` 和 `post` 向量；普通自环、零权、无输入的供应变迁、无输出的消费变迁都合法。每个初值、弧权和目标分量均为非负整数。库所名和变迁名在各自集合内唯一。多个目标可放在同一数组中，空数组只查询库所有界性。

```json
{
  "places": ["buffer"],
  "initial": [1],
  "transitions": [{"name":"duplicate","pre":[1],"post":[2]}],
  "targets": [[5],[1000000]]
}
```

变迁使能要求每个库所至少有 `pre` 指定的令牌，射击一次的标识为 `m - pre + post`。容量、重置弧、禁止弧、未知字段、重复 JSON 键、非整数或错维向量均会返回诊断。输入样例见 [错误模型](examples/invalid-reset.json)。

## 看懂输出

| 字段或状态 | 含义 |
| --- | --- |
| covered / node | 至少一份正证据成立。树节点支配目标时给出编号，ω 可以覆盖任何有限门槛。仅由真实射击轨迹证明时 node 为空。 |
| uncoverable | 全树每个使能分支均已展开或由同路径重复闭合，所有节点均无法支配目标。 |
| unknown | 达到节点预算时仍有未展开的使能边，已有节点和可用的有限轨迹尚未证明目标。 |
| bounded / maximum | 完整树中该库所可达到的最大整数令牌数。各库所的最大值可能出现在不同标识。 |
| unbounded / omega_node | 该节点首次出现相应的 ω，按树节点编号追溯可找到生产环。即使树尚未完成，这条正证据仍然有效。 |
| witness | 自初标识按顺序射击的有限变迁名及终态。`null` 表示没有附上具体轨迹。 |
| missing | 此节点受预算影响尚未展开的使能变迁。未完成时，尚未出现 ω 的库所给出 unknown。 |

```sh
python3 omega.py examples/exclusive.json
python3 omega.py examples/pipeline.json --nodes 2 --witness-states 0 --json
python3 omega.py examples/producer.json --witness-states 64
```

`--nodes` 包含根，默认 10000。恰好达到上限且所有使能边均已闭合时结果仍为完整。`--witness-states` 限制具体 BFS 保存的不同状态数，默认为 2000，可设为 0。对一百万件的目标，三节点树足以给覆盖证明；有限采样通常只能为较小的目标附上实际路径。调用成功返回 0（含未决），输入、证书或文件错误返回 2。需要自动化时读 JSON 的 `complete`、`queries[].status` 和 `places[].status`。

## 对照实例与验证

| 模型 | 可自行复算的结论 |
| --- | --- |
| [两库所守恒环](examples/ring.json) | 空闲与忙碌工位总数为 2，每个库所最大为 2，故 `[1,2]` 不可覆盖。 |
| [两级生产线](examples/pipeline.json) | 6 个节点，节点 1 首次产生原料 ω，节点 3 首次产生成品 ω。 |
| [互斥车间](examples/exclusive.json) | 7 个节点，A、B 库存可分别任意大，两个车间同时拥有一件成品不可覆盖。 |
| [单库所净增](examples/producer.json) | 初始一件，每次复制净增一件。 |
| [固定点加速](examples/fixed-point.json) | 节点 10 的三次加速要回访先前不满足支配关系的祖先。 |

```sh
python3 v0/probe.py
python3 tests/validate.py
python3 tests/requery.py
```

[算法与证书结构](evidence/certificate.md) · [预先写下的判据](evidence/protocol.md) · [真实参照](evidence/references.md) · [阶段记录](evidence/stages.md) · [完整演示输出](evidence/demo.txt) · [验证原始输出](evidence/validation.txt)。

适用范围为有限库所、有限变迁、给定有限初标识的普通加权 P/T 网。覆盖查询采用逐分量下界；例如初值为 2 且每次增加 2 时，目标 3 可由标识 4 覆盖。不同路径会保留独立副本，含大量并发选择的树可能很大。源代码与原创样例采用 [MIT 许可证](LICENSE)，无需下载第三方包。

[独立评审与复验记录](reviews/README.md)
