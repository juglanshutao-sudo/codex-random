# 异读码簿 · Suffix Weft

给 `A, B, C` 分别分配 `ab, abba, bab`，把源符号连续写成码字后，`abbabab` 既可以读作 `A C A`，也可以读作 `B C`。异读码簿会找到这个七字符反例，还会给出可以交给同学或同事复核的最短长度证书。当任意有限消息都只有一种读法时，工具给出一组可逐项核查的余串。

## 第一次运行

在本目录使用 Python 3.9 或更新版本。只用标准库，无需安装依赖或联网。

```bash
python -B weft.py analyze examples/fado.json my-proof.json
python -B weft.py verify examples/fado.json my-proof.json
python -B weft.py verify examples/delayed.json evidence/delayed-proof.json
python -B weft.py replay examples/fado.json my-proof.json
```

第一条分析论文中的码表，把证书保存为 UTF-8 JSON。第二条重新读取码表与证书，复核两排切分及最短长度。第三条演示有前缀重叠但仍唯一可译的码表。码字 `0` 是 `01` 的前缀，产生余串 `1`。它遇到码字 `11` 时又回到 `1`，其他码字都不能使它缩为空串，因此任意有限消息都没有两种分段。

自建码表时使用 JSON 行数组，每行含两个字符串字段，如下所示。

```json
[{"id":"点","word":"0"},{"id":"盘","word":"010"},{"id":"折","word":"101"}]
```

用这个例子得到 `0|101|010` 和 `010|101|0`。同样长的其他最短解可以存在。单位是 Unicode 码点，字符保持原样，组合字符和预组字符分别处理。源 ID 必须唯一且非空。两个 ID 可以拥有同一码字。空码字会产生长度零的冲突，空表只能编码空消息。

## 给另一个人验算

将码表、证书和本目录交给复核者，运行 `verify` 即可。验证模块 `checker.py` 只依赖输入格式模块，未调用求解器。证书绑定排序后的源 ID 和码字映射的 SHA-256，调整输入行顺序仍可复核。程序返回 0 代表取得有效结论，2 代表输入、路径或证书有错，3 代表求解的比较预算用尽。大码表可以加 `--limit 50000`，其计数包括首词组合和每个扩展候选的前缀比较。预算只约束求解阶段。重新执行时可提高预算。成功分析才原子替换指定证书文件。

有限码表问的是所有有限消息的唯一可译性。它与读取前缀时能否立刻确定第一个符号是两个命题。当前工具支持显式码字、无限次重复和精确匹配；带噪声的传输模型、无限码表和持续流的解码延迟属于其他问题。

## 从证书逐步读出证明

`replay` 先校验证书，然后从已保存的两列源符号重建步骤。每行列出新追加的符号、两边消去公共前缀后各自剩下的字符、左右已写长度及累计长度。累计长度取两边已写长度的较大值。FAdo 例先有右余 `ba`，左边追加 `C=bab` 后出现左余 `b`，下一步右边追加同一个符号后出现右余 `ab`。最后左边追加 `A=ab`，双方在长度 7 同时读完。回放复核了两列拼接、终点对齐和最短长度。[完整碰撞回放](evidence/v3-collision.txt)

试试这个新编的循环码表。首词 `0` 和 `01` 产生右余 `1`。左边用 `111` 超前两字，右边再用 `111` 超前一字。两次超前回到余串 `1`，可以继续追赶；每步都留下非空余串。终点列出初始边、后继边个数，并核对所有目标均在闭包中。对有多条循环的码表，会列出全部合法边，并从真实初始分歧中选一条可达循环展开。[完整闭包回放](evidence/v3-cycle.txt)

```bash
python -B weft.py replay examples/shuttle-loop.json evidence/shuttle-loop-proof.json
python -B weft.py verify examples/fado.json examples/forged-longer.json
python -B weft.py verify examples/delayed.json examples/forged-closure.json
```

后两条为故意篡改的证书，预期退出码为 2。第一份把双方都追加 `A`，两列确实拼出了同一条九字符流。校验器仍能定位到源符号 `C=bab` 所产生的 `b → ab` 边，并报告目标势主张为 9、允许上界为 7。第二份删去闭包首个必需余串，诊断给出导致遗漏的两个首符号。这样可以追查是哪一步推翻了结论。[实际错误输出](evidence/v2-diagnostics.txt)

## 如何证明

1. 如有歧义，可删去两条分段开头相同的源符号，最短冲突必由两个不同的符号开始。首词的公共部分必须逐码点吻合。取较长首词相对较短首词的余串作为状态。
2. 每步在短边增加一个码字。较短一方可以继续追赶、与长边对齐，或者超过长边。余串为空代表对齐成功。其他可达状态均为输入码字的真后缀，状态数有限。前驱同时记录新加的源 ID 和长短两边何时翻转，最终可复原两条消息。
3. 初始代价为首词最大长度，每步代价为此次伸出原有长边的字符数。非负边的 Dijkstra 最短距离等于最终编码长度。通过时保存全部可达余串；检查器自行生成初始余串和合法转移，验证集合闭合且排除空串。
4. 发生冲突时，重新编码两个不同源序列给出上界 L。证书还记录所有小于 L 的距离作为势函数，其他后缀和终点默认取 L，起点取零。检查器对每条有约束作用的边检查“终点势 ≤ 起点势 + 边长”。沿任一见证路径累加得到长度至少为 L。起点势已为 L 的边自动成立。这使最短性可以独立复核。

## 运行过的验证

```bash
python -B probe.py
python -B test_weft.py
python -B measure.py
```

| 阶段 | 目标与变化 | 实测 | 遗留问题 |
| --- | --- | --- | --- |
| V0 | 直接枚举拼接出来的流，建立独立的最短碰撞基线 | 14 个二进制短词任选三个共 364 表，限 12 位发现 118 表的碰撞，长度 2–7 的计数依次为 26、42、14、32、2、2 | 有限枚举对另 246 表无法全局下结论 |
| V1 | 实现带权余串搜索、双分段回放、闭包和势函数验证、JSON 保存与重读 | 118 个最短长度逐表吻合，246 份全局唯一证书通过独立算法检查。7 组测试覆盖空表、Unicode、预算、损坏证书、最短性与输入错误 | 检查器与求解器都逐对比较长前缀，大码表的主要开销仍在候选匹配 |
| V2 | 根据独立审查中“真实较长碰撞也能伪造最短主张”的案例，为违反约束的边附上源符号、主张值与允许界 | 两份随附篡改样例都以 2 拒绝，回归逐项核对具体的边、符号和数值 | 验证通过时仍需解释余串怎样在两边移动 |
| V3 | 从已有证书逐步重放双解析；逐条列出闭包的合法边，从起点走入一个可达循环 | 对 364 张码表逐张回放并核对终点；新编双状态循环实测两次交替领先；10 组作者测试通过 | 大闭包的全边回放会较长，可用普通 verify 获取简要结果 |

V1 冻结版另由独立审查者用前缀树计数自动机核查了 522 张码表，365 个唯一可译结论与 157 个最短碰撞均吻合。审查者还试验了同步延长两列解析的伪证书。[独立验收记录](reviews/acceptance.md)　[V3 作者测试](evidence/v3-tests.txt)

V0 逐长度计数保存在 [v0-baseline.json](evidence/v0-baseline.json)。FAdo 例的 319 字节证书已保存并用另一进程重新打开。在同一文件上制造预算耗尽、码表指纹不符后再次验证和重新生成，命令、退出码和文件摘要见 [命令行实录](evidence/v1-cli.txt)。全部作者测试的运行输出见 [v1-tests.txt](evidence/v1-tests.txt)。

压力例使用 320 个词 `z`、`za`、`zaa` 依次增加长度，共 51,360 码点。求解阶段检查 153,120 个候选，产生 319 个不同非空余串，证书为 53,761 字节。三个常规码表只检查 6–15 个候选。原始记录含 24、64、160、320 词的分项耗时和证据大小，耗时随设备而变。[v1-scale.json](evidence/v1-scale.json)

## 对照与适用范围

- Gusfield 的讲义用后缀图证明了唯一可译判定，并列出两种后缀消除边。本项目输出可检查的双分段及其最短长度。已读图模型与构造证明。[The Unique Decipherability Problem](https://www.cs.ucdavis.edu/~gusfield/itunesU/UDproblemshort.pdf)
- FAdo 论文第十页演示用程序返回两条不同分段，为课堂或编码设计者实际使用反例提供了工作流。本文保留其三个码字作外部样例，实测最短串长度为 7。FAdo 还支持由自动机表示的语言。本项目处理有限显式表。查阅了论文示例，未运行 FAdo。[Implementation of Code Properties via Transducers](https://www.dcc.fc.up.pt/~nam/resources/publica/ciaa16.pdf#page=10)
- Rodeh 用后缀树减少重复比较，说明为何共享前缀应单独作压力测试。本文的朴素遍历没有该论文的运行界。查阅了 IBM 作者摘要。[A Fast Test for Unique Decipherability Based on Suffix Trees](https://research.ibm.com/publications/a-fast-test-for-unique-decipherability-based-on-suffix-trees)
- 《Information and Coding Theory》第 1.2 节区分唯一可译和即时译码，附录 A 给出 Sardinas–Patterson 定理。测试采用其唯一可译例和三元码表，核对前者的证书及后者四字符反例。[Information and Coding Theory](https://eclass.uoa.gr/modules/document/file.php/MATH598/information-and-coding-theory_compress.pdf#page=161)

本项目是供课程和编码者使用的离线基础算法工具。使用情境来自上述公开课程与 FAdo 示例，未经用户访谈或课堂计时。负责人为 P16。原创实现、文档、样例标签及生成证据按 [MIT 许可](LICENSE) 提供。引用的数学样例标明出处。外部资料的权利归原作者。
