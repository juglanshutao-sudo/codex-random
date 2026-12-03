# 区间法庭 · Interval Court

两份记录只说“交接可能紧接简报，也可能在稍后”，另一份记录确认“交接一结束就开始跟踪”。把这些观察分别写成一行约束，即可推出简报一定先于跟踪。需要检查所有记录能否同时成立时，求解器可以给出一组具体起止顺序，交给同事逐条核验。

使用 Python 3.10 或更新版本，无第三方依赖。进入本目录后运行：

```sh
python court.py close examples/dispatch.json
python court.py solve examples/dispatch.json -o witness.json
python court.py verify examples/dispatch.json witness.json
python court.py compose m m
```

交接示例的一个模型为 briefing [0, 1]、handoff [1, 2]、tracking [2, 3]、shift [0, 3]。四个整数标记四次不同的端点时刻，实际时间和相邻时刻的间隔任意。回放逐条列出观测到的关系及其是否属于允许集。

## 写一个网络

```json
{
  "intervals": ["采访", "直播"],
  "constraints": [
    {"id": "转录-21", "left": "采访", "right": "直播", "allow": ["m", "o"]}
  ]
}
```

每行描述左区间相对右区间的关系。行内多个标签表示任一个成立，所有行同时生效；可以反向填写同一对区间。未声明的区间对初始允许全部关系。空允许集立即冲突。自环必须包含 eq。约束 id 唯一，区间名和 id 是最长 128 字符的非空白字符串。每个网络支持 1–32 个真区间和最多 4096 行约束。

| 标签 | 左区间相对右区间 | 逆标签 |
|---|---|---|
| p | 结束早于右区间开始 | pi |
| m | 结束恰好等于右区间开始 | mi |
| o | 先开始，在右区间内部结束 | oi |
| s | 同时开始，先结束 | si |
| d | 起止均严格位于右区间内 | di |
| f | 后开始，同时结束 | fi |
| eq | 起点和终点均相同 | eq |

逆标签对应把左右区间交换。所有区间均满足 start < end。比如 m 与 mi 允许端点相接，p 与 pi 要求两者之间存在严格先后。组合查询 `compose m,o d` 中两个参数依次是 A→B、B→C，输出 A→C 的可能标签。

## 判读输出

| 命令和状态 | 含义 | 退出码 |
|---|---|---|
| close · path_consistent | 三元推理达到不动点，每个 pair 保留可能的标签。全局可行性仍待求解 | 0 |
| solve · sat | model 给出已核验的整数端点秩 | 0 |
| close / solve · unsat | 问题有矛盾。冲突说明位于 conflict | 1 |
| solve · unknown | 搜索节点预算已用完，还存在未搜索的分支 | 3 |
| verify · valid | 所有原始行的 observed 均符合 allow | 0 |
| verify · valid 为 false | 至少有一行违例，报告列出其 id | 1 |
| 格式错误或文件错误 | 错误信息写入 stderr | 2 |

close 和 solve 的 pairs 采用输入顺序，每个无向区间对显示一次。若 closure 为 conflict，pairs 记录发现矛盾当时的状态。input_intersection 给出直接参与该区间对交集的输入行；empty_path 给出导致空交集的三元关系；endpoint_search_exhausted 表示全局分支检查已穷尽。冲突说明不保证最小。

```sh
python court.py close examples/closed-trap.json
python court.py solve examples/closed-trap.json --budget 1
python court.py solve examples/closed-trap.json --budget 21
python court.py close examples/impossible-log.json
```

上面四条分别得到 path_consistent、unknown、unsat、unsat。预算是精确搜索展开的节点数，默认 10000。预算为 0 时仍执行完整闭包，因此可立即报告局部矛盾。节点数可复现，但每个节点的运算量随网络变化。

网络或用于 verify 的结果可从标准输入 `-` 读取。每次只可从 stdin 读一个 JSON。输出默认写 stdout，`-o 文件` 会在其父目录内创建临时文件并原子替换目标，父目录须已存在。源网络和用于回放的结果文件受到覆写保护。已有普通目标会被替换。

## 算法与检验

三个区间至多有六个有序端点位置。实现枚举六个秩上所有合法区间三元组，生成 169 个原子复合单元。传播反复用 A→C 和 C→B 的组合收缩 A→B，同时维护逆关系。

精确阶段先固定单原子约束。每个原子将四个端点划成有序等价类。合并相等端点后，严格先后边构成有向图。出现环意味着该分支矛盾。一个无环图按最长路径赋整数秩，就得到该分支的一条候选时间线。如果它违反一条析取约束，依次为该约束的每个允许原子建子分支。任何解都必须落入其中某个分支，每次分支都会固定一个新关系。搜索最坏情形为指数级。有解模型还会按原始记录重放。

```sh
python -m unittest -v
```

测试另写端点比较函数，对照 169 格复合表、2197 组三元单原子网络，以及从四区间 23917 种可实现关系组合得出的 300 组带析取的网络判定。示例是作者编写的合成数据。研究依据见 [设计记录](DESIGN.md)，阶段与实测输出见 [版本记录](HISTORY.md)。

## 将全局矛盾发给同事核验

```sh
python court.py prove examples/closed-trap.json --budget 15 -o contradiction.json
python court.py check-proof examples/closed-trap.json contradiction.json
```

第一条以 1 退出并写入反证。第二条以 0 退出，报告 15 个节点中有 8 个矛盾叶。单独的 `prove` 在原始记录上分情况构造证书，预算与 `solve` 分别计量。有解时返回模型（退出 0）；预算用尽时返回 unknown（退出 3）。证据与输入网络绑定，调整约束后应重新生成。篡改证据时 `check-proof` 返回 valid=false 和出错位置（退出 1）。

反证采用先序节点列表。split 指定原始行 id，其子树依次覆盖该行允许的所有原子，顺序为 p m o s d f eq fi di si oi mi pi。empty 叶引用原始空允许集。cycle 叶列出首尾相接的端点不等式，每条写作 [起点编号, 终点编号, 来源行 id]。第 i 个区间的起止编号分别为 2i 和 2i+1（从 0 计数）；null 来源表示区间本身起点早于终点。在该分支所有仍允许的关系下，每条边均保证起点小于等于终点，且环内至少有一处严格小于，因此这些断言无法共存。输入绑定使用键排序、紧凑 JSON 的 SHA-256。

独立模块 proofcheck.py 只依赖标准库。它通过四个有序位置重建关系语义、检查每条不等式的来源和严格性，并验证全部分支都闭合。可单独导入其 check(network, certificate) 核验结构已校验的网络。

## 定位应回查的原始记录

```sh
python court.py core examples/audit-disagreement.json --reduce-budget 36 -o core.json
python court.py check-core examples/audit-disagreement.json core.json
```

这份合成交接审计有七条记录。下面三条已足以造成矛盾：

| 原始 id | 观察 |
|---|---|
| recon-7 | 值班可以在审计前结束，也可以与审计完全同起同止 |
| export-4 | 导出过程严格位于值班内部 |
| audit-6 | 导出必须与审计同起或同止 |

如果值班在审计前结束，内部的导出也会在审计前结束。如果值班与审计重合，导出就严格位于审计内部。这两种情况都与 audit-6 冲突。check-core 核实了这三行本身无解，并重放三个删行模型。一行单独从这个核里删去，其余两行就可以同时成立。模型位于 core.necessity_witnesses，以删去的 id 为键。源网络还存在另一组矛盾；修改一条后需再次检查整个网络。

core 先生成反证，也可用 `--proof 之前的反证.json` 复用已核验的证据。它先丢弃反证未引用的行，再从前往后测试去除每一行后是否仍无解。每次仍无解就保留更小的反证；每次得到模型则将其保存为当前行必要性的证据。报告包含缩小后的原始行、无解证书、删行模型和各次试验实际耗费的节点数。

`--budget` 限制开始时为原网络寻找反证的节点数；`--reduce-budget` 限制所有删行试验合计节点，两者默认各 10000。第一次搜索若超限，输出 unknown（退出 3）。已有基准反证时，压缩预算耗尽仍可交付已证明无解的子集（退出 1）；尚缺必要性证据的 id 列在 unresolved。即便压缩预算为 0，未被初始反证引用的行也会被剔除。

minimality 为 irreducible 表示这个核中的每一行都有删行可行模型。一个网络可以有多个这样的核，大小也可以不同。check-core 逐项检查核是原始声明的有序子集、核的无解证明成立且每个必要性模型满足删行后的全部剩余约束。证据一旦与输入不匹配，将以 1 退出并说明原因。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
