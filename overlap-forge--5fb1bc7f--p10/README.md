# Overlap Forge · 字符串等式补全与证书回放

给定 `aa = ε`、`abb = ε`，词 `aabb` 可以先删掉开头的 `aa`，得到 `bb`；也可以删掉结尾的 `abb`，得到 `a`。Overlap Forge 从这条分歧导出 `bb → a`，再用新规则寻找下一条分歧。适合调试有限字符串等式、学习 Knuth–Bendix 补全，或给某次正规形计算留一份可以重新检查的证据。

## 运行、导出、重开

在本目录运行。需要 Python 3.8 或更新版本及标准库，实测环境为 CPython 3.12.14。输入与证书均为本地 UTF-8 JSON。

```sh
python3 -B forge.py run examples/chain.json -o report.json
python3 -B forge.py explain report.json --against examples/chain.json
python3 -B forge.py verify report.json --against examples/chain.json
```

`run` 未给 `-o` 时把证书写到标准输出。给出输出路径时会原子替换该文件，父目录须已存在。以后只要保留 `report.json`，同一工具就能用 `explain` 和 `verify` 重新打开。提供 `--against` 可一并核对字母顺序、等式、查询词及预算是否来自指定输入。命令退出码 0 表示报告已生成或成功核验，2 表示输入、文件或证书错误。自动化调用应读取报告的 `status`。

主例第三轮揭示了为什么只检查原始规则不够。第二轮刚导出的 R4 出现在下一条分歧中。在字母序 `a < b` 下，与 `ab` 同长的 `ba` 较大，得到 R5。

```text
第 1 轮  aabb → bb，aabb → a    加入 R3  bb → a
第 2 轮  abbb → b， abbb → aba  加入 R4  aba → b
第 3 轮  abaa → ab，abaa → ba   加入 R5  ba → ab
第 4 轮  全部 15 个临界峰已汇合
查询     baba —R5@0→ abba —R2@0→ a
```

[打开主例的完整证书](evidence/chain-report.json) · [查看四个实例的命令行实录](evidence/cli-run.txt)

## 换一组输入

新建 `my-input.json`。例如交换 `z` 与 `a` 的次序会改变等长规则的取向。下例的 `az` 将改写成 `za`。

```json
{
  "alphabet": ["z", "a"],
  "equations": [["za", "az"], ["zz", ""]],
  "words": ["azaz", "azza", ""],
  "limits": {"new_rules": 8, "peaks": 100, "steps": 100, "query_steps": 50}
}
```

```sh
python3 -B forge.py run my-input.json -o mine.json
python3 -B forge.py explain mine.json --against my-input.json
```

字母从小到大排列，1–32 个互异的可打印 Unicode 码点。匹配按码点，区分大小写，不做 Unicode 归一化。空词写作 `""`，显示为 ε。每条等式恰有两侧，最多 64 条，每侧最多 64 个码点。重复及自反等式保留在原输入，初始化时跳过冗余规则。可省略 `words` 或传入最多 16 个查询词，每词最多 256 个码点。可省略整个 `limits` 或任何单个预算。

| 预算 | 默认值 | 上限 | 消耗与中断 |
| --- | ---: | ---: | --- |
| `new_rules` | 16 | 64 | 仅统计派生规则。已发现两种不同不可约终点而无法再加入规则时停止 |
| `peaks` | 2000 | 20000 | 全轮累计，开始处理一个峰即计一次，即使归约中途暂停。新增规则后重开整轮也计数 |
| `steps` | 10000 | 50000 | 全轮累计，从两条首步之后开始统计归约。用尽但已不可约时仍可完成 |
| `rule_length` | 64 | 128 | 新规则左侧允许的最大长度。超限时保留分歧 |
| `query_steps` | 1000 | 10000 | 每个查询词单算，耗尽后返回已走过的前缀 |

下例将可新增规则数设为 1。报告给出已证的 R3，并指出 `abbb` 的两个分支分别停在 `b` 与 `aba`。对整套等式能否在此策略下完成补全，此次运行的结论是**未知**。使用下节的 resume 命令可以从已核验的分歧继续。

```sh
python3 -B forge.py run examples/budget.json -o partial.json
python3 -B forge.py explain partial.json
```

`status=closed` 表示当前规则集终止且合流，完整归约的查询具有唯一正规形 `canonical`。`status=budget` 表示未证闭合，`reason` 指明触及哪项预算。此时查询可给出当前规则下的不可约词 `irreducible`。查询自身预算不足会标为 `paused`，保留最后抵达的词和完整路径。[打开预算中断证书](evidence/budget-report.json)

## 从预算断点续跑

`resume` 先独立核验整份旧证书，包括半途停止的两条路径、最后一个峰的位置及已用预算。核验通过后，它从原来的规则对和偏移继续计算。命令接受新的**总预算**，须提高上次的停止原因对应的预算，各项预算均不可降低。规则、字母顺序和查询从断点载入。可选的 `--against` 核对的是**旧预算输入**。运行成功后，输出的报告内嵌新预算，可再用 `verify` 或 `resume` 打开。已闭合报告请用 `verify` 或 `explain`。

```sh
python3 -B forge.py resume partial.json --new-rules 12 --against examples/budget.json -o continued.json
python3 -B forge.py verify continued.json
python3 -B forge.py resume evidence/v3/mid-steps.json --steps 2000 --against examples/half-peak.json -o finished.json
python3 -B forge.py verify finished.json --against examples/chain.json
```

支持 `--new-rules`、`--peaks`、`--steps`、`--rule-length` 和 `--query-steps`。峰数预算中断时，从尚未计费的 `pending` 峰开始。归约步数中断时，保留已计费的活动峰和两条路径，继续当前端点。新增规则数或长度触限时，直接从已证的两端尝试添加规则。新增规则后，依然需要重开整轮。查询使用续跑后得到的规则集重新归约。

主例在第 16 步暂停时，已启动 21 个峰。它停在 `bba` 的第二臂，第一臂已到 ε，第二臂已从 `bab` 走到 `abb`。提高预算后，补全生成器仅再枚举 3 个峰、执行 7 个归约步。独立核验器会回放断点历史，这些数字仅计补全生成阶段，未测量墙钟加速。最终报告与从头计算的 24 峰、23 步报告逐字节相同。含嵌入峰的实例和仅含自重叠的实例也已实测。[证书与实跑对照](evidence/v3/cli-run.txt)

## 如何检查证书

1. 从 `input.equations` 独立重建原始规则。规则按 shortlex 严格下降，先比较长度，再按字母表比较同长词。任意相同的左右上下文保持此严格序。有限字母表上的 shortlex 良基，因此任意改写路径终止。
2. 每条派生规则指向 `round`。这一轮最后一个 `visits` 项给出临界词 `word`、两条首步 `arms`、各自后续的 `traces` 及终点 `ends`。每步为 `[规则编号, 起始位置]`，编号从 1 开始，位置从 0 开始。两条路径只能用该轮开始前已有的规则。从同一词得到的两个终点原本就等价，加入定向等式保留原表示的同余关系。
3. 生成器用规则左侧的相对偏移枚举重叠。每次新加规则，重开整轮。归约按最左出现位置决胜，同位置选编号较小的规则。最后一轮须覆盖每对规则的自重叠、相互真交叠、包含及相同左侧的异规则。相离的两步可以交换，重叠的两步就是某个最小临界峰加上上下文。全部峰可汇合给出局部合流，再由终止性得到合流。
4. `checker.py` 直接读取证书，使用另一套枚举法，先找完整子串包含，再拼接两方向的真前后缀。它逐峰核对、逐位置回放、核算预算，验证所有新增规则、查询和最终状态。漏掉闭包轮的任何峰都会被拒绝。检查器只与生成器共用 JSON 输入契约。峰预算中断时 `pending` 保留第一个尚未处理的峰；其他补全预算中断时，证据在最后一项 `visits`。

## 自检与边界

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/reproduce.py
python3 -B evidence/v3/compare.py
python3 -B evidence/v0_probe.py
```

测试以逐词暴力枚举作为第三方算法基线。它遍历长度至多 3 的全部非空二元规则左侧组合，在长度至多 5 的词上核对所有最小峰和重数。主例另有独立代数基线：把 `b` 记为循环群 C4 的 1，`a` 记为 2；遍历长度至多 8 的 511 个词及其所有归约选择，核对唯一终点。固定种子的 60 个双等式实例覆盖其他组合，另有证书篡改、相同左侧、空串、反向字母表、空预算和错误输入测试。CLI 复现实测包含修改查询、导出、从新进程重开和拒绝漏峰证书。[V1 测试实录](evidence/test-run.txt) · [V2 绑定回归](evidence/v2/README.md) · [最终 14 项测试](evidence/v3/test-run.txt)

本实现保存完整逐峰证据，适用于可人工审阅的小型字符串表示。不消去旧规则，因此报告可能较长，重复扫描也会消耗预算。上表约束工作计数，未设置墙钟时间或字节配额。部分表示的补全可能无限；不同的规则加入顺序可能花费不同预算。当前不处理带变量的项、逆元声明或规则最小化。

## 需求与参照

- Groups.jl 的公开示例在有限表示群的字问题中遇到补全未完成，并给出调高规则上限后重试的工作流。这是区分“得到正规形”与“当前预算用尽”的实际使用场景。[Groups.jl](https://github.com/kalmarek/Groups.jl)
- GAP KBMAG 用规则上限、序及合流检查处理群和幺半群表示。本项目提供显式的停止原因和峰证据，只实现字符串 shortlex。[KBMAG 手册，第 2 章](https://gap-packages.github.io/kbmag/doc/chap2.html)
- libsemigroups 可按重叠长度调度，检查规则之间是否含有子词。这里保留全部规则和原始编号，采用完整重扫，并把嵌入峰单独纳入独立检查。[libsemigroups 的 Knuth–Bendix 辅助函数](https://libsemigroups.github.io/libsemigroups/group__knuth__bendix__helpers__group.html)
- Ben Lynn 的交互式等式推理演示允许选择示例、运行补全并改写项。本项目面向离线复查，将字符串的每次替换位置及新规则的因果来由保存到可重开的 JSON。[Fighting for Equality](https://theory.stanford.edu/~blynn/compiler/eq.html)

本地前作 Overlap Court 检查给定的严格缩短规则，并追踪其临界分叉。这里从**等式**出发，自动加入可重放的新规则，在每次加入后重新枚举重叠，涵盖等长的 shortlex 改写。实现、测试与示例为本项目原创，交付包没有复制上述程序代码或媒体素材。离线运行只使用 Python 标准库；外部参照仅以链接列出。

[版本与遗留记录](VERSIONS.md)
