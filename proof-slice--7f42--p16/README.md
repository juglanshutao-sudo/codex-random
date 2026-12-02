# ProofSlice · MILP 证书切片器

用标准库 Python 3.10+ 审计一个已完成的 VIPR 1.0/1.1 证明，找出一个中间界用到的推导，将它导出为可以交给 `viprchk` 的独立证书。适合调试 SCIP 精确求解的界与分支证明。入口是命令行，输入与输出都可离线保存。

## 三步查一个界

在本目录运行以下命令。示例有一个整数班次和一个连续成本。整数班次必落在 `shift <= 0`、`shift >= 1` 两支之一。两支分别推出 `cost >= 1`，合并后才能单独对外证明这个下界。

```sh
python3 proofslice.py audit examples/two-shifts.vipr
python3 proofslice.py rows examples/two-shifts.vipr
python3 proofslice.py slice examples/two-shifts.vipr combined -o /tmp/combined.vipr
python3 proofslice.py audit /tmp/combined.vipr
```

导出保留 3 条模型约束，8 条推导中选取 5 条，原来的 9 号行变为 7 号。`rows` 返回每行的完整表达式、直接前提、未解除的假设。`leftcost` 虽然写着同样的下界，却依赖左支，指定它导出会返回退出码 5 和未解除的假设名。[导出示例](evidence/combined.vipr) · [编号对照](evidence/v1-map.json)

另一个样本要求整数批次数位于 [1/3, 2/3]，两次取整得到互相冲突的界。可用行名、带引号的编号或 `@last` 指定目标。

```sh
python3 proofslice.py slice examples/empty-window.vipr wholehigh -o /tmp/upper.vipr
python3 proofslice.py slice examples/empty-window.vipr '@last' -o /tmp/infeas.vipr
```

第一条将目标行的系数设为新最大化目标，证明 `batch <= 0`。第二条保留原目标，证明模型不可行。对等式用 `--side lower` 或 `--side upper` 选一端。导出总会保留所有原始约束，展开旧 `OBJ` 的实际系数，按目标重写 RTP，移除原证明的原始解。导出物表达目标行本身；其求解目标和区间有可能与输入不同。已有输出在内存复验成功后原子替换，禁止覆盖输入。

## 支持与诊断

- 变量名与行名内部的百分号原样保留，例如 `hazard%rate`。文件头支持独立的 `%` 注释标记，CON/DER 行边界及 DER 最后使用编号后的行尾支持上游行注释。其他位置按所在区块的语法读词。
- 全文件核对模型、给出的每一个可行解、有限原始端点的解见证、每一条推导与最后一条推导的结论。方向、系数、上下取整和严格矛盾判断采用有理数；浮点容差为零。
- `lin` 检查同向组合及支配；`rnd` 要求非零系数均为整数且属于整变量；`asm` 产生局部假设；`uns` 核对两支支配、同一整数表达式的相邻半空间，以及分别解除后的假设集合。输出重新计算引用及最后使用编号。
- `lin weak`、`lin incomplete` 返回 `incomplete`（3）；请先用 VIPR 完成器处理。`sol` 推导和未知规则返回 `unsupported`（4）。`SOL` 区给出的可行解是另一种语法，已经支持。
- 失败诊断写入标准错误。2 是格式或证明错误，5 是目标选择错误，6 是输入输出错误。推导算术错误给出最先失效行、声称的不等式、带权前提和失败原因。正常 JSON 写入标准输出，退出码为 0。
- 可验证原始端点单独给出的范围。当需要有限对偶端点或证明不可行时，要求最后一条推导直接证实 RTP。源文件的每行都必须可重放，即使外部检查器已在较早行找到所需目标，后面出错仍然会报告。

## 独立交叉检查

检查器与示例来自上游提交 `99eec197a49b2bd9ad33c1f4c7afabe93caa6511`。Python 代码独立实现规范；参考可执行文件只供验证。Linux 安装 Git、G++、GMP 开发头文件后可在项目目录运行：

```sh
git clone https://github.com/scipopt/vipr.git /tmp/proofslice-vipr
git -C /tmp/proofslice-vipr checkout 99eec197a49b2bd9ad33c1f4c7afabe93caa6511
sh build_reference.sh /tmp/proofslice-vipr /tmp/proofslice-build
python3 crosscheck.py /tmp/proofslice-build/viprchk /tmp/proofslice-vipr/examples > /tmp/proofslice-check.json
```

原始对照涵盖两份原创证明、五个上游完成样本及其切片、三处破坏性修改、两份需完成的证书，并检验百分号标识符往返与注释位置。两个上游文件的推导相同，注释不同。完整报告含输入 SHA-256、参考返回码和原始检查器输出。参考程序遇到已证明的目标可以提前成功，故双实现一致仅适用于列出的文件；内部重放也检查目标之后的行。[逐例运行数据](evidence/crosscheck.json)

## 参照与取舍

1. VIPR 规范定义精确取整、支配关系和分支解除。此处关注已完成证书的一条独立推导；没有完成器、解截止规则或完整 LP 求解器。[VIPR 1.1 规范](https://github.com/scipopt/vipr/blob/99eec197a49b2bd9ad33c1f4c7afabe93caa6511/cert_spec_v1_1.md)
2. VIPR 自带独立 C++ 检查器、全证书收紧器和 HTML 转换器。本工具提供目标选择、错误前提和原新索引对照。完整证明与切片均交给其检查器复核。[VIPR 工具与样本](https://github.com/scipopt/vipr)
3. SCIP 精确模式描述证明生成和补全的边界。此处保留显式的未完成状态，供研究者决定是否先补全。[SCIP 10 精确模式](https://scipopt.org/doc-10.0.0/html/EXACT.php)

方法背景及上游建议引用：[Cheung、Gleixner、Steffy，IPCO 2017](https://doi.org/10.1007/978-3-319-59250-3_13) · [Eifler、Gleixner，SIOPT 2024](https://doi.org/10.1137/23M156046X)

## 工程与来源

`calculus.py` 实现精确行代数，`vipr.py` 解析并重放，`proofslice.py` 负责选择、重写和原子导出。`examples/` 两份证书均为本项目手写。`evidence/` 保存真实输出与导出物。项目实现与原创输入按 [MIT](LICENSE) 发布。验证使用上游检查器（其源码内有 MIT 声明），上游样本通过指定 checkout 读取，未随项目复制。开发工具为 Python 标准库、Linux shell、外部 GMP 检查器和 verification-before-completion 核验流程。责任槽位为 20261201-7f42d6a9/P16。阶段记录见 [研发日志](STAGES.md)。

## 内存与切片代价

`audit` 按 DER 的最后使用索引释放已过期的行向量、推导参数和假设集合，保留足以诊断非法晚引用的行名和编号。报告的 `peak_live_derivations` 是核对当前行之后、释放本轮前提之前的实际在存推导条数。`-1` 表示没有可利用的释放提示。`rows` 和 `slice` 仍要保留整图供任意目标查询。依赖遍历只访问目标可达边，输出前按原拓扑次序排列所选行。最短证明搜索超出此依赖切片操作的范围。

```sh
python3 -m unittest discover -s tests -v
python3 benchmark.py --viprchk /tmp/proofslice-build/viprchk > /tmp/proofslice-benchmark.json
```

对照使用相同的校验内核、相同的输入字节和两个独立子进程，分别保留整图或按最后使用索引释放。每个条件重复三次，交替运行次序。预期有紧密释放提示的长链将降低 Python 峰值分配，若无法下降则该条件反驳预期；预期完全依赖的长链不会减少 DER 条数。Python `tracemalloc` 覆盖解析及算术重放，依赖遍历在停用跟踪后单独计时，每次重放做 11 次遍历。原始记录另含 Linux 进程峰值 RSS。源/切片都经外部检查。下表给出同一次 Linux 运行的中位数。

|推导数 / 参数位数 / 结构|源 → 切片字节|可达推导|保留 → 释放的峰值 Python 字节|保留 → 释放的活跃行数|依赖遍历 µs|
|---|---:|---:|---:|---:|---:|
|64 / 8 / 独立行|3,427 → 193|1|105,939 → 34,063|64 → 1|0.782|
|800 / 8 / 独立行|43,102 → 195|1|1,109,127 → 256,559|800 → 1|0.831|
|800 / 8 / 单链|44,596 → 44,621|800|1,124,363 → 257,883|800 → 2|185.600|
|800 / 160 / 单链|118,380 → 118,405|800|1,150,211 → 258,195|800 → 2|180.623|

仅在这些构造条件内，两项预期获得支持。完全依赖的链因规范化和文件头增加 25 字节；实际证书的引用宽度与有理数增长决定成本。对 800 行的 8 位与 160 位单链，保留整图重放的中位数为 133 和 145 毫秒；这四个固定条件无法估计通用复杂度常数或真实求解器的速度提升。[原始 24 次测量及环境](evidence/v3-benchmark.json) · [边界测试](evidence/v3-tests.txt)

[独立审查、发现的问题与复验](reviews/README.md)
