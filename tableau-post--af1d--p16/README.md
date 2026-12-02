# Tableau Post · 可逆杨表

将一列可重复的符号编码为 RSK 插入表 P 和记录表 Q。保存的 JSON 可交给另一位读者，对方仅凭两张表就能按原顺序恢复词，并检查任何一次顶替路径。适合讲解重复字母的行插入、核查手算表，以及从脚本生成小型组合例题。

## 从原词到表，再从表恢复

在本目录用 Python 3.9 或更高版本运行，无需安装第三方包。下面以九件邮件上的分拣字母为例。每件邮件贡献一个符号，位置从 1 算起。

```sh
python3 -B post.py forward examples/mailroom.json -o pair.json
python3 -B post.py inspect pair.json --step 7
python3 -B post.py inspect pair.json --backward --step 3
python3 -B post.py reverse pair.json -o recovered.json
python3 -B post.py verify pair.json --expect examples/mailroom.json
```

原词为 `C A C B B D A C A`。插入第七封邮件的 A 时，第一行第二格的 B 被顶到第二行，替换第一格的 C。C 落在第三行第一格，Q 在该格记上 7。倒着做三步恰好撤销第七次插入，回到形状 [4, 2]。可直接读[保存的表对及证书](examples/mailroom.pair.json)与[两次操作的终端实录](examples/replay.txt)。

只检查一个自定义词或手写表对也可以。以下管道恢复 `[3,-8,-8]`。

```sh
python3 -B post.py forward --word '[1,3,2,2]'
echo '{"P":[[-8,-8],[3]],"Q":[[1,3],[2]]}' | python3 -B post.py reverse
python3 -B post.py forward examples/mailroom.json --trace -o pair.json 2> insert.jsonl
python3 -B post.py reverse pair.json --trace -o recovered.json 2> remove.jsonl
```

`inspect --step k` 显示完成 k 次操作时的状态。正向从空表算起，逆向从完整表算起。k 可以取 0，省略则显示最后一次操作。机器轨迹每行一个 JSON 对象，`step` 为原词位置，`symbol` 为插入或恢复的符号，`corner` 为增删格，`shape` 为操作后的行长。每个 `route` 项是 [行, 列, 原值, 新值]，空格用 null 表示。常规输出写 stdout，轨迹和输入错误写 stderr。错误返回 2。命名输出先在同目录写完再替换。

## 字母与表

词是一个 JSON 数组。字母可以全为整数，含零或负数，也可以全为 Unicode 字符串，按 Unicode 码点字典序比较。一个字符串为一个完整符号，包括多字字符串。空词写作 `[]`，空表对写作 `{"P":[],"Q":[]}`。原样保留大小写和 Unicode 规范形式。

P 从上往下逐行存储，各行左齐，行长不增；行内弱增、列内严格增。Q 与 P 同型，1 到词长的每个整数恰好出现一次，行列严格增。正向找到一行中第一个**严格大于**来值的格子，顶下原值；没有这样的格子就在行尾增格。逆向依次删除 Q 中最大的标号，从 P 的对应格取值，在上一行找到**严格小于**携带值的最右格并交换，直到首行上方得到原符号。该严格不等式保留重复符号的顺序。

原创的[印章词 A](examples/same-p-a.json)和[印章词 B](examples/same-p-b.json)产生相同的 P。A 的第二个位置延长首行，B 的第二个位置开辟次行，因此 Q 的 2 落在不同格。运行两次 forward 后交换比较 Q，即可看出恢复词时为何需要两张表。

## 为什么两份词可以有相同的 P？

```sh
python3 -B post.py knuth examples/same-p-a.json examples/same-p-b.json --moves
```

该命令输出共同形状 [2,1]、从 P 底行向上读出的规范词 ["wax","ink","seal"]，以及变换链 `[[1,"K1"]]`。从原词第 1 个位置取连续三项 ink,wax,seal，交换前两项，就得到第二份词。同类的任意两个词均可生成完整的变换链。若 P 不同，输出第一个不同格的坐标和两侧符号，空格用 null 表示。

每条指令为 [三字窗口的起始位置, 关系]，位置从 1 算起，按照上一步产生的新词取窗口。K1 是 xzy ↔ zxy，其中 x≤y<z；K2 是 yxz ↔ yzx，其中 x<y≤z。重复字母也可变换，例如 121 ↔ 211 使用 K1，212 ↔ 221 使用 K2。生成器沿插入路径逐行把左右两个词变为共同行读词，再逆向连接右侧步骤。省略 `--moves` 时只判类和输出规范词。要求具体路径时，最坏情况下可产生 O(n²) 步；给出的是一条可复算的路径，不保证步数最少。另一种字母集可直接用 JSON 词文件传入。

## 证书与接口

保存记录包含 `format`、`P`、`Q` 和 `certificate`。当前格式为 `tableau-post/1`。证书的 `shape` 给出末形，`growth_cells` 的第 k 项是第 k 步新增长的坐标，可从空形开始逐个加格。两个以 `_positions` 结尾的字段给出原词中一条最长弱增和一条最长严格降子序列的位置。按前驱保存的耐心排序法独立计算两条序列的长度，分别等于第一行长度和行数。并列解时，生成器按确定性规则选出一条。验证器精确比对形状和增长格；对子序列则核对位置类型、范围、下标严格递增、字母比较关系和独立算出的最优长度。例中 [2,4,5,8] 与 [2,4,5,6] 都是合法的最长弱增见证。

`verify` 还会把恢复词重新插入并逐格比对。原始表对只需两个大写字段 P、Q；校验结果以 `saved_certificate_checked` 区分有无随附证书。完整记录的一致性是数学性质。要核实某一份外部原词，请使用 `--expect`。

Python 脚本可直接 `from tableau import forward, reverse, certificate`。前两者分别返回二元组与列表。可选回调 `visit(event, P, Q)` 得到一次操作后的表；若要保存快照请复制表，避免修改运行中的数据。reverse 在副本上操作。certificate 的参数为已知互相对应的 word、P、Q。

本工具采用经典单词行插入，适用于排列与含重复项的词。Q 采用标准表约定。输入文件一次读入内存。n 个符号、h 行、最大行宽 w 时，插入和逆向路径的比较次数上界为 O(nh log(w+1))；证书另需 O(n log(n+1)) 时间，表与证书占 O(n) 个元素。严格递减的大词会形成很深的路径，输出完整轨迹可达平方量级。

## 实证与参考

- SageMath RSK 手册给出半标准表的逆像 1,3,2,2，并提醒调用者确认输入表类型。直接观察到该例最后两个 2 同处第一行。这里将它作为精确正逆回归，并为原始 JSON 表对增加坐标级诊断。手册有通用双词和多种变体，本项目集中在单词。 [SageMath RSK 与 RSK_inverse](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/rsk.html)
- Magma 手册例 H154E21 实际展示两个七字词共享 P 且 Q 各异，并给出两个 Q 和逆像。测试逐格核对两张 Q。这个例题记录了用户可按步骤完成的比较工作流；我们据此推断，需要保留 Q 才能可靠地传送并复原词。这里可直接交换 JSON 文件并观察指定步。 [Magma 手册的单词例](https://www.math.uzh.ch/sepp/magma-2.26.5-dm/html/text1816.htm)
- SymCat 给出整数矩阵增长图局部规则、两条边界对应 P/Q，以及词的 Greene 定理。测试按网格顶点递推生成另一份完整 P/Q 并逐格对照。应用的形状证书提取定理中 k=1 的最长子序列见证，另行提供每一步新增格。 [SymCat 的 RSK 章节原稿](https://raw.githubusercontent.com/PerAlexandersson/symmetricfunctions.com/master/tex-source/rsk.tex)

这些比较基于阅读具体手册与公开例的本地复算。测试未调用 SageMath 或 Magma 可执行程序。

## 验证与许可

```sh
python3 -B -m unittest discover -s tests -v
python3 -B post.py verify examples/mailroom.pair.json --expect examples/mailroom.json
```

测试涵盖 3,280 个长度 0 到 7 的三字母词，与独立增长图逐格对照；另直接枚举大小 0 到 5 的 364 个同型合法表对，逐对执行逆向再正向。CLI 测试使用独立进程写盘、重开、校验、读标准输入，以及检查错误输入对已有输出文件的影响。[开发前验收与 V0](docs/acceptance.md) · [证书修订与 Knuth 变换验证](docs/verification.md) · [MIT 许可](LICENSE)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P16-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
