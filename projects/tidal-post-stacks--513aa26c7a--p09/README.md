# 潮汐邮栈

一局单人纸牌。沿河道摆出九到十二张邮牌，用三张到站单依次签收。合并相邻两堆时，你决定哪一堆盖在上面。留在上面的章可能是后面最后一枚可用的章。

**直接上桌**　下载 [九张邮牌](examples/cards.svg) 和 [到站单与航行簿](examples/journal.svg)，用浏览器打开，各自按 A4、原尺寸 100%、无页眉页脚单面打印。纸边校准线应为 20 mm。剪下邮牌和到站单，保留航行簿。也可照着抄在小纸片上。示例航次为 `78F7CCB784`，种子为 46。

![示例牌样](evidence/cards-render.png)

## 一局怎么玩

1. 按邮牌编号从左向右排成一行。三张到站单另按第 1 至第 3 站排好。
2. 选两堆相邻邮牌。两堆的**顶牌纹章相同**或**整堆总重相等**，就能合并。任选一堆完整盖在另一堆上，保持堆内顺序。新顶牌决定纹章，所有牌的单牌邮重相加决定总重。需要时扇开下层牌查数。
3. 任何位置的堆，若顶章与总重同时符合**当前最前面那一单**，可连堆带单封存、移出。可以放弃当下的签收机会。每次操作后把河道靠拢，左右邻接关系随之改变。
4. 三单送达且河道清空即胜。仍有邮件而无合法动作时停航。一张牌也能单独签收。每步恰好让河道少一堆，一局至多走初始牌数那么多步。

记录时从左到右重数**当前堆的位置**。`L2` 合并位置 2 和 3，保留左堆在上。`R2` 保留右堆在上。`S2` 签收位置 2。纸牌上的原始编号用来确认身份，终端方括号按顶到底列出原始牌号。

## 终端对局与印制

Python 3.9+，无第三方依赖。以下命令从本目录执行。

```sh
python3 -B post.py play examples/ferry.json
python3 -B post.py new /tmp/post-7.json --seed 7 --cards 12 --marks 3 --max-weight 3
python3 -B post.py print /tmp/post-7.json /tmp/post-paper
python3 -B post.py new /tmp/post-custom.json --seed 46 --tickets A4,C4,B8 --attempts 5000 --budget 200000
```

开局可试 `moves`、`L1`、`hint`，然后输入 `save /tmp/mid.json`、`quit`。再用 `python3 -B post.py play /tmp/mid.json` 打开并输入 `undo`。每次提示只给一个仍可全数送达的动作。在败线可退回较早一步。存档内含完整开局与操作历史，重开时重新核查每一步。印制总是从存档的原始开局出发。new 和 save 会覆盖指定文件，print 会在指定目录写入 cards.svg 与 journal.svg。

章域按 A 锚、B 桥、C 帆、D 灯顺序取前 1–4 种，单牌重量在 1 与指定上限（最大 9）之间。默认生成器先试着将随机牌列合并到三堆并排定三单，再搜索验证。指定三单时直接检验随机开局。可复现编号由种子、实际牌列及到站单共同计算。保存开局可跨实现版本重放。

默认最多抽 300 局，所有候选共享 45000 个搜索状态预算。抽不到或超限时报告原因。求解器枚举去重后的后继，状态由当前每堆的可见章、整堆重量及余单组成。物理上另一堆在顶若只改变牌号，可继续在终端自由选择，统计解题分支时两个等价后继计一次。只接纳既有可赢首步又有必败首步的开局。示例十种首步后继中四种可赢，该比例描述有解首步的数量，并非随机走完全局的胜率。

## 从纸上走法找回分叉

把日志每步的动作与位置写在一起，例如第 2 堆留左顶记作 `L2`。可在命令行顺序输入，也可用 UTF-8 文本，每行若干步，以空格或换行分隔。文本首行写“航次”及纸面页眉的十位航次号。以下两个示例属于十牌渡单 AEB2981075。

```sh
python3 -B post.py replay examples/branch.json L2 L1 L2 --voyage AEB2981075
python3 -B post.py replay examples/branch.json --log examples/branch-loss.txt --retry /tmp/post-branch.json
python3 -B post.py play /tmp/post-branch.json
python3 -B post.py replay examples/branch.json --log examples/branch-delivered.txt
```

复盘从纸样开局起算，即使传入的同航次存档已走过几步。每步先检查是否合法，再标明这一步过后还有没有送完三单的走法。首次从可赢转入不可赢时，终端列出走错前的河道与顶到底牌序。两份示例的前八步相同，此时两堆锚邮分别重 8 和 2，两张余单也依次取锚 8、锚 2。败线第九步把它们合成一堆，失去分开签收的机会。[纸上败线](examples/branch-loss.txt) · [完整送达记录](examples/branch-delivered.txt)

`--retry` 把首次失去胜线前的位置存入指定文件；一直可赢时则保存记录末尾。可在这个位置重开，用 `moves` 自己选下一步，需要时用 `hint` 看单步提示。记录中有非法动作时，输出指出动作编号、原文与合法前缀长度；航次不符或动作无效时保留原有的重试文件。记录导入仅支持文本动作码。每次核查最多搜索 200000 个状态，达到上限时终止并报告。

## 复现与证据

```sh
python3 -B evidence/v0_probe.py
python3 -B verify.py
python3 -B verify_pack.py
python3 -B verify_replay.py
sha256sum -c evidence/v0.sha256
```

基线用九牌穷举所有路径，测试“任选顶章能否产生实质岔路”。同一开局可走出 2016 条胜线和 7116 条败线，首步有两类直接落入必败分支。超重订单对照为零胜线。[V0 原始输出](evidence/v0-raw.txt)

验证脚本从标准命令启动对局、印制和重开存档，读取两张 SVG 的卡号、章与重量，对一条胜线和一条无合法步的败线逐步模拟实物牌序。六张小局遍历两套订单及 64 种章序，以不带记忆化的物理牌堆枚举核对每个可达局面；另外检查 9–12 张生成、坏存档、非法步与预算耗尽。[V1 运行结果，含剧透](evidence/v1-raw.txt) · [收件页渲染](evidence/journal-render.png) · [阶段记录](evidence/stages.md)

## 参照、差异与使用条件

- Bicycle Accordion 展示了位置和顶牌如何影响后续叠牌。本作只允许相邻邮堆相并，另用整堆总重判断资格。[规则](https://bicyclecards.com/how-to-play/accordion)
- Simon Tatham’s Portable Puzzle Collection 的局面 ID 与保存历史启发了纸单和终端共用航次的设计。[通用操作](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/common.html)
- PySolFC 的提示、撤销与辅助选项启发了单步提示和可回退对局。[辅助选项](https://pysolfc.sourceforge.io/doc/assist_options.html)

已有项目 domino-scorebook 会在落子时烧掉邻牌，peg-table 使用限和出牌。此处把相邻聚合、继承顶章、有序精确签收放进同一套局面约束。上述外部作品作为概念参考，其源码与图像未复制。项目内 Python、图形与文字原创。使用环境需可显示中文的 SVG 阅读器，纸样首选思源或 Noto 中文字体，亦可使用系统中文回退。屏幕上已实际渲染检视两页与数码纸牌推演。实体印刷、剪牌、真机纸张缩放及真人试玩未测。

## 两页纸一起换版

`python3 -B post.py print examples/ferry.json /tmp/ferry.zip` 会生成一个含 cards.svg 与 journal.svg 的完整 ZIP。下载或复制纸样时可以携带这一个文件。解压后按首页的打印说明操作。

向目录印制时，两个公开文件名共同指向该目录隐藏子目录 `.tidal-post` 中的同一版；切换前必须写完两页。第一次覆盖 V1 普通文件时保留原版，有只读页即拒绝换版。终端还会打印当前版本的固定路径。若别的进程正好在重新印制，从这个固定路径读取两页可锁定同一版。移动整套目录时须连同隐藏子目录一起移动。每个不同版占两张 SVG 的空间，相同版复用。目录模式需要 POSIX 文件锁和支持符号链接的文件系统，ZIP 模式只需 Python 标准库。

验证印制故障、正常覆盖及 ZIP 重开：`python3 -B verify_pack.py`。[V1 故障复现](evidence/v2-before.txt) · [V2 修复后记录](evidence/v2-raw.txt)
