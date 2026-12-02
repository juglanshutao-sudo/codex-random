# 距离还原簿 · Turnpike Proof

一把缺失刻度标签的尺子留下 15 个点间距离。哪些刻度可能属于原来的尺？示例有两个答案：`0 1 4 10 12 17` 和 `0 1 8 11 13 17`。两者的 15 个距离完全一样，即使翻面也不能重合。这个命令行工具会列出每一种规范坐标，附上每段距离来自哪两个点，再以另一种枚举法检查是否漏解。

## 运行一次完整核验

在本目录使用 Python 3.10+，只需标准库。示例输入是 JSON 正整数数组；同一个长度出现几次就写几次，次序任意。

```sh
python3 turnpike.py solve examples/homometric.json > /tmp/rulers.json
python3 turnpike.py verify examples/homometric.json /tmp/rulers.json
python3 turnpike.py solve examples/repeated.json
python3 turnpike.py solve examples/impossible.json
python3 -B -m unittest -v
```

第一条命令保存所有解。每个解的 `points` 是从零开始、严格递增的坐标。`pairs` 中的 `[i,j,d]` 表示第 i、j 个点相距 d，点的编号从 0 开始。第二条返回 `{"verified":true,"canonical_solutions":2}`。从文件中删去一组解，或修改一条距离再核验，命令将退出并返回状态 2。[完整输出](evidence/homometric.json) · [复验结果](evidence/verification.json)

重复距离例恢复 `[0,1,2,3,4]`，长度 1、2、3、4 的重数依次为 4、3、2、1。无解例 `[1,1,3]` 要求三个点，端点距离 3 无法由两段 1 相加得到，输出空的 solutions 数组。输入须表示非空整数点集的全部无向距离；空袋恢复单点 `[0]`。只要元素合法，长度不是三角数的袋子也会产生空解集。非法元素、损坏的 JSON 或无法打开的文件返回状态 2。

## 为什么能列全

设袋中有 m 项，点数 n 由 n(n−1)/2=m 决定。固定两端为 0、W，其中 W 是最大距离。每个已放点对从袋中扣去恰好一次。未放点 x 和已放或未放点 y 的距离均不超过 max(x,W−x)，而 x 到两端的这两个距离仍在袋中。因此剩余最大距离 L 一定可由某个未放点和某个端点实现，下一步只需试 x=L 与 x=W−L 两种情况。

放入 x 要同时扣掉它与每个已放点之间的距离，逐项检查重数。恰好耗尽时取当前坐标与其镜像序列中字典序较小者。两个路径得到相同的已放坐标时，剩余袋由初始袋唯一确定，可安全合并。每步增加一点，两种候选覆盖每个可行补全；故搜索结束时结果既可复核又完整。

## 怎样独立检查

`verify` 先逐行验证点号、距离和重数，要求每个无序点对恰出现一次，然后从所有可能的左端距离中按升序选择内点。每次选点时检查到两端和已选内点的距离是否可扣减，据此独立枚举所有可行坐标。它排除漏报、重复和伪造的无解报告。该算法无需扫描整数区间 1..W，超大坐标也可处理。两种搜索在最坏情况下均可能指数增长，验证器可能比初次求解更慢。整数距离须精确，缺失、测量误差和同坐标多点超出模型。

V0 对 Bloom 例独立穷举 1,820 把尺。V1 测试枚举直径 1..10 的 1,023 种有端点摆法，得到 558 个不同距离袋，逐一比较全部解。另穷举 210 个长度为 6、元素为 1..5 的袋子，含无解输入；测试还会修改见证和删除解，确认检测有效。[设计、三项来源与验收](DESIGN.md) · [V0 原始输出](evidence/v0.txt) · [V1 测试](evidence/tests-v1.txt)

## 限定搜索工作（V2）

P01 的独立评审用 8,008 个候选袋和六类伪造证书核验了正确性，并指出大规模组合搜索缺少时间保证。两个命令都可加 `--max-states K`。这里的一个状态是从 DFS 待办栈取出并处理一次的节点，包含叶节点。读文件、计数、检验证书，以及一个节点内逐一试候选所花的工作另外发生；K 不承诺具体秒数或内存上限。省略上限会完成全搜索，`--stats` 可以单独打开计数。

```sh
python3 turnpike.py solve examples/homometric.json --max-states 0
python3 turnpike.py solve examples/homometric.json --max-states 9 > /tmp/limited-rulers.json
python3 turnpike.py verify examples/homometric.json /tmp/limited-rulers.json --max-states 10
python3 turnpike.py verify examples/homometric.json /tmp/limited-rulers.json --max-states 90
```

第一例返回 `incomplete`，尚未报告任何解，仍有一个状态等待探索。第二例完成求解。第三例已核对两组逐对见证，独立枚举尚未结束，输出 `"verified":false`。第四例完成独立核验。遇到部分解算报告时，验证器检查已经列出的每个见证，返回 `partial_report`。两类未完成结果退出状态均为 3；完整返回 0，非法输入或证书返回 2。若由三角数或唯一最大距离条件直接证明无解，零预算也可返回完整空集。

`states` 表示已展开状态数，`pending` 表示中断时栈中待处理的状态数；`candidate_tests` 和 `rejected` 分别是尝试的点和违反约束的点数；`revisits` 是求解器跳过的已访问状态数。独立验证器按升序扩展，不会重复构造同一有向序列。各端口使用相同的状态限额定义，各算法一个状态内的候选数可能不同。[V2 测试](evidence/v2/tests.txt) · [V2 有界验证示例](evidence/v2/limited-verification.json)

## 镜像去重减少了多少工作（V3）

设 P 是已放的点集。把每个点 x 换成 W−x 会保留 P 内所有距离，两种状态具有完全相同的剩余袋。P 的任意补全经反射会成为另一状态的补全，最终规范坐标相同。求解器现在以两方向中字典序较小的一方作为访问记录的键，只扩展先到的一方。独立验证器保留原有的升序枚举，便于交叉检查。

同一数据上比较 V2 的有向状态键与 V3 的镜像键，完整搜索、同样的候选顺序及其余检查均保持一致。137 个袋子的全部规范解在两种求解和独立核验中逐项相同。下表是实际展开节点的总数。

| 样例 | 袋子数 | 有解数 | V2 有向状态 | V3 镜像状态 | 独立核验 |
|---|---:|---:|---:|---:|---:|
| Bloom 反例 | 1 | 1 | 17 | 9 | 90 |
| 连续刻度，3..18 点 | 16 | 16 | 216 | 152 | 152 |
| 聚集刻度，7..10 点 | 40 | 40 | 1149 | 599 | 23591 |
| 稀疏刻度，7..10 点 | 40 | 40 | 572 | 306 | 3943 |
| 稀疏例的一个最短距离增加 1 | 40 | 0 | 180 | 110 | 2429 |

聚集与稀疏例复用 0..39 的种子，每次从整数范围内无放回抽样。变更一个距离的 40 个实例均完成搜索后证明无解。这里只测节点，镜像比较需要额外的坐标变换。无解时仍可能要展开指数多的状态。

```sh
python3 -B compare_search.py /tmp/turnpike-search.jsonl
cmp /tmp/turnpike-search.jsonl evidence/v3/search.jsonl
python3 -B -m unittest -v
```

V1 基线来自提交 ae7b846。将 [V2 补丁](evidence/v2/from-v1.patch) 应用到该版本的 turnpike.py 可还原有界搜索中间阶段；V3 默认合并镜像。额外测试遍历 Bloom 两种算法的每个状态截断位置，检查未完成与完整判决及 CLI 退出码，并重跑独立评审的 8,008 个袋子和 128 个抽取实例。[逐例数据](evidence/v3/search.jsonl) · [测试](evidence/v3/tests.txt) · [评审脚本复验](evidence/v3/review-replay.txt)
