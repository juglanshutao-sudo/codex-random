# 缺文补字台 · Lacuna Type

为自己的手稿建立一本按上下文检索的补字簿。输入同一作者或同一题材的完整文本做训练，在转写稿里标出已知长度的缺口，逐处比较建议，再导出一份保留原有段落和换行的校订稿。适用于能数清缺了几个字符、又需要保留编辑判断的文字整理。

示例是一组原创的虚构海湾值守札。看到「见□旗缓行」，常见的「红旗」也说得通，但值守簿对缓行使用青旗。训练样本同时包含两种旗语。排名第一的「青」和第二的「红」都保存在记录中。「山□落在」缺的「雀」从未出现在训练文本中；示例编辑手填这个字，货单末尾则继续留缺。

## 试用与覆核

需要 Python 3.10 或更新版本，全部依赖来自标准库。Linux/macOS 命令在本项目目录执行。输出文件及版次目录均须使用新名称，父目录须已存在。

```sh
mkdir run
python -B lacuna.py train demo/training.txt run/model.json
python -B lacuna.py suggest run/model.json demo/manuscript.txt run/session.json
python -B lacuna.py edit run/session.json run/edition
```

最后一步每次显示一个缺口及其前后文。输入显示的序号选用候选，输入 `=雀` 可手填，输入 `?` 留缺。手填的 Unicode 码点数须与缺口相同。逐项完成后打开 `run/edition/corrected.txt`。同目录 `decisions.json` 记录每个缺口原位置、候选、选中序号、手填值及文本散列。可以反复用同一会话输出不同版次。中途退出会丢弃本轮选择。

用随附选择文件重放示例，或单独运行留出评估。

```sh
python -B lacuna.py edit run/session.json run/replayed --answers demo/answers.txt
python -B lacuna.py evaluate run/model.json demo/heldout.txt run/evaluation.json
python -B -m unittest -v
```

已生成的实物包括 [补字会话](evidence/session.json)、[校订稿](evidence/edition/corrected.txt)、[逐处裁定](evidence/edition/decisions.json)、[保存的训练模型](evidence/model.json) 和 [全部留出样本及排名](evidence/evaluation.json)。

## 自备材料

- **语料**用 UTF-8 纯文本，每行一个完整片段。系统保留字母大小写、空格、标点与全角字符，忽略空白行并在行界切断统计。选相近文体能减少无关词汇。整个流程在本机运行，模型中含短文本片段，会话保存输入手稿全文。
- **手稿**用 `[[1]]` 至 `[[8]]` 标记一到八个未知 Unicode 码点。相邻缺口可独立裁定。上下文止于最近的另一处缺口或行界。双层方括号为保留语法。分解音标、组合表情按实际码点计数。未知长度、跨行缺口和图像输入超出当前范围。
- **留出样本**每行一个完整句，在一个已知片段外加 `⟦ ⟧`，如 `新来的值守只记⟦水⟧位，没写风向。`。评分前移除真值，仅传入两边文字及长度。评估拒绝和训练完全相同的行以及重复测试行。近似重述仍可能与训练集共享短语。
- **重放选择**按会话顺序每行写一个序号、`=手填文字` 或 `?`。任何一处无效都会阻止本次导出。会话固定生成时的候选，两处缺口的决定互不反馈。

## 分数与候选来源

训练正向和逐行逆序两套字符计数，每个方向记录 0–3 个已见上下文字。对字符 c，先算加 0.5 平滑的一元概率，再对每个存在的、更长的上下文 h 递推 `p(c|h) = (count(h,c) + 3 × p_shorter(c)) / (count(h) + 3)`。输入顺序、词表与全部计数可由训练文件重建。该项目没有预训练权重。

单个缺字穷举训练字表。多个缺字分别从左、从右解码，按方向累计对数概率，每步各保留 32 个前缀，最后合并候选。对每个候选分别累加正向与反向的字符条件对数概率，取两者平均排序。`left-beam`、`right-beam` 标识该词如何进入候选池，`alphabet` 表示单字穷举。会话内的 `left_log` 与 `right_log` 可核查两个方向。`Δlog` 是与本缺口首选的自然对数差，首选总为零。这个差值没有进行置信度校准。束搜索可能漏掉两侧综合最优的长串；代码没有封闭词典，能组合训练字表里的字符。

## 留出结果与失手处

41 行训练材料产生 188 个不同字符。16 条另写的短句各遮挡一个一字或二字片段，使用完全相同的模型、束宽、词表、返回条数，比较双侧推断与仅从左侧生成并评分的消融。名单在 [demo/heldout.txt](demo/heldout.txt)。这是说明编辑工作流的小样本，语料与考题来自同一作者，常见短语有意重复。三至八字的宽度只做了软件测试。

| 方法 | 首选命中 | 前五命中 |
| --- | ---: | ---: |
| 双侧 | 10/16 | 12/16 |
| 仅左侧 | 10/16 | 11/16 |

「见⟦青⟧旗缓行」由第二升到第一。「光从⟦东窗⟧照进来」从五名外升到第五。「换⟦灯芯⟧，再擦木箱」添加右侧证据后降到第二；同一套平滑计数也支持「铜铃」。另有两处训练字表之外的答案「雀」「琥珀」，以及两处字表内但未入前五的「油布」「小舟」。已有记录只支持本次实验，真实文稿需要编辑者核对。

## 参照与来源

1. Ithaca 团队展示史家面对残损铭文时比较多个复原假设的工作，并给出六个缺失字符的实例。本作采用多方案与人工取舍，使用创作者自己的文本训练。当前没有古文专业数据、地点年代归属或史学专家实测。[Google DeepMind，Predicting the past with Ithaca](https://deepmind.google/blog/predicting-the-past-with-ithaca/)
2. TEI 的 gap 条目用 quantity 和 unit 标注缺四个字符的不可读处，另举范围长度及整行缺失。本作实现相同的定长需求，使用纯文本标记并另存裁定，当前没有 TEI-XML 往返或范围长度推断。[TEI P5，gap](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-gap.html)
3. NLTK 语言模型文档示范训练多阶计数、用上下文评分及对数累计。本作独立训练双方向字符计数，实现插值和平滑，返回定长解码结果；当前没有 NLTK 的模型族、困惑度接口或无限长度生成。[NLTK，Language Modeling](https://www.nltk.org/api/nltk.lm.html)

程序、测试、海湾札记、手稿和留出样例均为本项目原创。没有再分发引文、外部语料、第三方实现或模型。运行时使用 Python 标准库，Python 由 PSF License 许可。此项目没有另附开源授权。

**验证状态**　V0 通过相同左文更换右文的排序翻转探针。V1 已在 Python 3.12.14 作者自测，含七项自动化测试，留出原始排名和实际版次随项目保存。

## 哪些首选值得优先核取

编辑一份长稿时，可以用另一批已知答案估计一个分差门槛。会话按缺口展示「建议核取首选」或「请细查原稿」，同时列出紧邻缺口且确实与候选边字相接的训练片段和次数。两类缺口仍由编辑逐项决定，照常允许手填和留缺。

```sh
python -B lacuna.py calibrate run/model.json demo/calibration.txt run/policy.json --target-accuracy 0.85 --min-support 5
python -B lacuna.py evaluate run/model.json demo/heldout.txt run/triage-evaluation.json --policy run/policy.json
python -B lacuna.py evaluate run/model.json demo/challenge.txt run/triage-challenge.json --policy run/policy.json
python -B lacuna.py suggest run/model.json demo/manuscript.txt run/triage-session.json --policy run/policy.json
python -B lacuna.py edit run/triage-session.json run/triage-edition --answers demo/answers.txt
```

分差取展示的首、次选对数分数之差，除以缺口码点数。入选至少须有次选、至少一侧观察到候选边字与已知上下文的训练接续。左右各查至多三个邻字。校准程序扫描开发集实际出现的每个分差，相等分差一同入选，选择达到目标准确率与最少建议数时覆盖最高的门槛，同覆盖取较小者。无可行门槛时全列为细查。模型文件 SHA-256 必须匹配。评估还排除校准和训练使用过的完整行。阈值从开发集得出，只在其余材料上评价。

| 材料 | 建议数 / 总数 | 建议中的正确 / 错误 | 列为细查 |
| --- | ---: | ---: | ---: |
| 24 条开发样本，估计阈值 | 9 / 24 | 8 / 1 | 15 |
| 原有 16 条独立于校准的留出句 | 8 / 16 | 8 / 0 | 8 |
| 6 条刻意改写惯例、引入新词的压力样本 | 5 / 6 | 2 / 3 | 1 |

阈值为每字 0.506585。开发集中常见邻字「着」支持句号，导致「礁石泛着⟦紫⟧色」被错误推荐。普通留出集有两个正确首选也被要求细查，其中「见青旗缓行」仅差 0.49959。「敲⟦门板⟧一下」在压力集的分差高达 2.15222；因「木鱼」常与两侧接续，模型仍自信地建议木鱼。局部接续无法辨识上文说明的例外或训练词表之外的答案。三个样本集由同一项目作者编写，且普通样本以短缺口为主。该门槛不能保证新卷宗或更长缺口的准确率。

查看 [阈值选择曲线及24条原始校准记录](evidence/triage-policy.json)、[普通留出逐例结果](evidence/triage-evaluation.json)、[压力样本逐例错误](evidence/triage-challenge.json) 和 [带训练接续证据的编辑记录](evidence/triage-edition/decisions.json)。旧版会话仍能打开，未指定策略的训练、候选与导出格式继续兼容。

**复核记录**　V1 的 [独立评审](reviews/p02.md) 以三个拉丁字母训练行试验了未知字符、CRLF 和人工补入「🪐月」。V2 将该例固化为回归测试。V3 加入按独立开发集估计门槛的编辑流程并在两组留出材料上实测。作者在 Python 3.12.14 运行全部十项测试。

[独立评审与最终复验](reviews/README.md)
