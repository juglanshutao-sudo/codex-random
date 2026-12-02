# Branch Goban · 围棋变化复盘

把围棋变化谱交给编辑时，可用一组命令回答三个问题：某条支线从哪里分开、提子后盘面是什么、把这条线单独导出后能否重新打开。输出使用 SGF 原坐标，左上角为 aa，先列后行。X 代表黑子，O 代表白子。适用于教学题、审稿与批量检查。

## 跟着一盘棋操作

Python 3.10 及以上，项目运行只用标准库。以下命令在项目目录执行。导出目标须是新文件。

```sh
python3 goban.py tree fixtures/ko-lesson.sgf
python3 goban.py show fixtures/ko-lesson.sgf --at '#2'
python3 goban.py show fixtures/ko-lesson.sgf --at 1.1
python3 goban.py show fixtures/ko-lesson.sgf --at 2.1
python3 goban.py extract fixtures/ko-lesson.sgf my-line.sgf --at 1.1
python3 goban.py show my-line.sgf
python3 goban.py show fixtures/ko-lesson.sgf --game 2
python3 goban.py audit fixtures/fault-study.sgf > my-diagnostics.json
bash verify.sh
```

从根节点开始，棋谱保留了黑提、黑停着、改摆题形三个选项。`1.1` 表示第一次分叉取第一个子节点，第二次分叉也取第一个，两种序号都从 1 起算。省略的后续分叉默认选第一支，直达叶子。`main` 一路取第一支。给 `'#2'` 加引号可停在第一盘的准确节点。第二盘从节点 1 重新编号。节点号是文件内每盘的前序号，m 是路径上已执行的着手数，摆子和评论均不加手数。改写树结构会改变节点号。

提劫线的第 1 手黑下 cb，取走 cc 的白子。第 2 手白停着，第 3 手黑走 ee，第 4 手白回提 cb，双方各得一枚俘子。选 `2.1` 时 cc 的白子从未离盘。两条线可在同一输入上反复比较。[原谱](fixtures/ko-lesson.sgf) · [树索引](evidence/tree.txt) · [独立导出的棋谱](evidence/recapture.sgf) · [该棋谱的实际终局输出](evidence/recapture.txt)

## 核对范围

- **树和局面**。解析多盘集合、任意嵌套子树、空节点、可重复取值的属性、续行和转义。读取显式 FF[4] 围棋谱，GM 缺省为 1，SZ 缺省为 19。列与行各支持 1–52，允许长方形。字节从 0 数起，行从 1 数起。支持每盘分别声明 UTF-8、ISO-8859-1 或 US-ASCII，缺省采用 ISO-8859-1。
- **规则审稿**。AB、AW、AE 可枚举点或矩形，重摆不增加俘子。PL 指定预期着子方。着手以 B、W 指定的颜色为准，连续同色在 JSON 中有提醒。先提相邻无气敌群，再检查己方气与简单劫。停着包括空值，以及双边至多 19 路时的 tt。注释保留劫的上下文，停着消耗一手，改摆打破原先的局面历史。俘子按提子一方累计。
- **输出**。`tree` 显示父子节点和源位置。`show` 列路径着手、提子、盘面、俘子与根节点对局资料。`audit` 给出每个成功节点的完整盘面和属性及失败节点的原因。`extract` 将选中祖先链的节点原始字节写成单线 SGF，保留编码、注释、标记及未知属性；游戏结果 RE 等原始元数据也随线保留。读者可按用途自行订正结果。
- **错误处理**。规则错误限制在出错分支，子孙标为 blocked 并附首个错误节点；合法兄弟可照常查看、导出。无效 SGF 括号或字符串结构导致整份文件解析中止。`tree`、`audit` 或选中无效节点的 `show` 返回 1；参数、结构、读取、导出失败返回 2；成功为 0。
- **边界**。采用固定的局部合法性策略。正式 FF[4] 允许记录非法着手，包括附 KO 的回提；本工具把这类节点报告为规则诊断。RU、KM、HA、MN 等按原谱保留，未实现各地规则自动切换、积分、形势判断、超级劫或显示手数重排。未做所有属性的语义合规审查。工具在内存中持有整份树与合法节点盘面，大集合应按单盘拆分后运行。[FF[4] 围棋规则](https://www.red-bean.com/sgf/go.html) · [属性说明](https://www.red-bean.com/sgf/properties.html)

## 立项和对照

2020 年 6 月的 OGS 讨论中，用户希望从导入的旧谱继续尝试分支，并保存复盘结果。他们提到 19 路棋局可能有数百手，重新摆回局面会耗费工夫。此项目针对交接中的一段工作：编辑选择已有变化，核验盘面，提取能重新打开的支线。验收用同一父局面的提劫和停着、含非法回提的树，以及外部发布的小样实测。[OGS 用户讨论](https://forums.online-go.com/t/load-sgf-into-demo-board-or-put-additional-moves-into-sgf-file-in-the-library/28746)

| 对照与查阅内容 | 本次选择和差距 |
|---|---|
| [BesoGo](https://raw.githubusercontent.com/yewang/besogo/master/README.md) 提供图形树导航、前后跳转及可选非法落子 | 这里用分叉序号查找路径，用 JSON 和单线 SGF 交给下游。尚无点击落子或编辑整棵树的能力。 |
| [Sgfmill 1.1.1](https://mjw.woodcraft.me.uk/sgfmill/doc/1.1.1/boards.html) 可复制方形棋盘、落子、提子，棋盘对象本身不维护历史 | 使用其独立解析器及棋盘实现生成 18 个节点的父指针和盘面参照。它的 Board 仅支持正方形，4×3 样本另按手算行串验证。 |
| [SGFC 2.3](https://www.red-bean.com/sgf/sgfc/index.html) 为 FF[4] 参考检查及纠正工具，能转换旧版本 | 这里定位一个节点并保留失败的兄弟变化以便审稿。语法恢复、旧版转换与广泛的属性检查仍是 SGFC 的优势。 |

## 来源、运行证据与责任人

`fixtures/ko-lesson.sgf` 和 `fixtures/fault-study.sgf` 为本项目原创、可再分发的教学谱。前者含两盘，后者有意包含局部错误。`fixtures/sgfmill-sample.sgf` 逐字节取自 Sgfmill 1.1.1 发布包的测试常量 `sgfmill_tests/sgf_moves_tests.py::SAMPLE_SGF`，有独立的 MIT 授权。三份均为测试或教学棋谱。原创代码与棋谱采用 MIT。[项目许可证](LICENSE) · [上游许可](fixtures/SGFMILL-LICENSE.rst) · [Sgfmill 发行包](https://pypi.org/project/sgfmill/1.1.1/)

负责人为批次 20261201-789b5e3a 的 P08。解析、规则、回放与命令入口分别在 `sgftree.py`、`rules.py`、`review.py`、`goban.py`。开发使用 Python、shell、官方资料及 Sgfmill 外部对照。独立审查状态见项目登记。[迭代、环境、来源校验和与复验办法](evidence/iterations.md) · [项目登记](project.json)

## 比较两条变化

    python3 goban.py compare fixtures/ko-lesson.sgf --at 1.1 --with 1.2

两条变化从节点 2 分开，回提后各方俘子数一致，盘面在 aa 和 ee 两处不同。JSON 保留共同祖先、两条分支的节点序列、终点轮次及俘子。相同盘面也可有不同的着手历史。[查看逐点差异的实际输出](evidence/v4/variation-diff.json)。

### 盘面相同，还能否立即回提？

```sh
python3 goban.py compare fixtures/ko-order.sgf --at '#4' --with '#8'
```

这两个节点都是第 3 手结束，轮白走，黑各提一子。左线刚在 cb 提走白子。右线先在 cb 提子，又交换了两手。两端盘面相同，`changed_points` 为空列表。读 `left.simple_ko_forbidden` 与 `right.simple_ko_forbidden` 可见左线白在 cc 回提会重现前局，右线已经可以回提。字段的值是禁止下一手落子的 SGF 坐标，或者 `null`（当前方没有立即简单劫禁点）。自杀、已有棋子等其他禁着理由仍由落子检查处理。[原始棋谱](fixtures/ko-order.sgf) · [实际比较](evidence/v4/after.json)

注释节点沿用同一历史；单独的 PL 节点按指定颜色计算禁点；停着或重新摆子后，可再用同一命令检查新的终点。导出后重新读取会沿祖先链恢复这些信息。若某盘根节点的字符集名无效，`audit` 的状态为 1，输出中该盘保留 `encoding` 和后代的 `blocked` 记录；同一集合里的其他对局继续出现在报告中。[含 NUL 的双局原始样本](fixtures/invalid-charset-collection.sgf)

[查看独立审查、修订和复验记录](REVIEW.md)
