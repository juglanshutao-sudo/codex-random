# 词梯排题室 · Ladder Atelier

用自己的英语词表制作一道可打印、可复查的换字谜。每步只能改变同一位置的一个字母，词长不变。起词和终词印在两端，学生从随题的词库里填满空格。作者可以看两条互相冲突的答案，屏蔽其中的词，再检查题目是否只剩一条最短路径。

## 试做一题

在本目录使用 Python 3.9+，无需安装依赖。以下命令适用于 Linux/macOS。导出目标须是尚未使用的目录，父目录须已存在。

```sh
python3 -B ladder.py new lake.json --dict examples/lakeside.txt --start LAKE --end MIST --title "Mist on the lake"
python3 -B ladder.py check lake.json
python3 -B ladder.py suggest lake.json
python3 -B ladder.py edit lake.json --block MIKE
python3 -B ladder.py check lake.json
python3 -B ladder.py export lake.json handouts --unique-only
```

第一次检查得到 5 步、3 条最短路径，并列出其中两条。两条示例都经过 MIKE。屏蔽它后，同样的 5 步只剩 LAKE → LIKE → LINE → MINE → MINT → MIST。用浏览器打开 `handouts/puzzle.html` 打印或另存 PDF；`handouts/answer.html` 单独给评分者。两份 HTML 各自包含排版，不依赖网络、脚本或外部字体。默认允许多解题，答案页会注明总数。无解时导出返回错误。项目本身允许保存无解的草稿。

## 修改与重开

工程 JSON 内嵌完整原始词库的规范化条目、端点、标题与屏蔽词。搬走词表后仍可重新打开、编辑和导出。也可以在文本编辑器中修改 JSON，再用 `check` 校验。若有其他人正在编辑同一文件，请协调手工修改。CLI 使用同目录的 `.editing` 标记协调并发编辑；进程异常终止留下的标记可在确认无活动编辑进程后移除。

```sh
python3 -B ladder.py edit lake.json --allow MIKE --start LIKE
python3 -B ladder.py edit lake.json --block MINT
python3 -B ladder.py check lake.json
```

每个词都是 ASCII 字母组成的一个完整条目。UTF-8 文本每行一个词，可含以 `#` 开头的注释和空行。导入会去除两端空格、统一大写、去重；非法行会带行号报错。可混合词长，仅端点同长的未屏蔽条目进入本题词库。反复指定 `--block WORD` 可屏蔽多个词；`edit --dict NEWFILE` 会替换词库，需同时解除已不存在的屏蔽词。端点须各异、同长、在库且可用。词义、词频、拼写教学价值由词表作者把关。打印会列出整个可用词库，大型词表会跨页。

`check` 以 JSON 返回 `status`、最短换字次数 `steps`、精确路径总数 `count` 和最多两条不同的完整路径 `witnesses`。无解为 `unreachable/null/0/[]`；语法、工程、输入与导出约束错误返回进程码 2。最短路径的唯一性仅对这个词库和当前禁词成立。

## 让多解题只留一解

运行 `python3 -B ladder.py suggest lake.json` 可查看所有**只添一个屏蔽词**即可得到唯一最短解的改法。结果按修改后的最短步数、再按词的字母顺序排列。示例的三个原始解中，禁用 LIKE 或 MIKE 均能留下五步唯一解。每个建议给出修改后的步数与完整见证。挑选合适的词，用 `edit --block WORD` 应用，再用 `check` 复核。建议命令只读取工程。

判定先取两条原始最短路径。若所禁词在这两条路径中都没有出现，两条最短路径一定仍然存在。因此只须逐个试禁两条见证中出现的中间词，重新计算可达性和最短解数，就能找全所有单词改法。禁用两条共有的词可能使新最短解变长，建议列表也包含这种结果。若原长度为 D 步，最多需做 2(D−1) 次额外求解。默认上限为 200 次；超限会在枚举前报告需要的实际次数。可用 `--max-checks N` 显式调整。

`already_unique` 表示无需修改；`single_block_available` 表示至少一种单词改法；`no_single_block` 表示已穷尽单词改法；`unreachable` 表示原本无解。后两种状态不搜索多词组合。输出里的 `minimum_blocks` 仅在已证实零次或一次足够时有数值。[示例建议](evidence/demo/suggestions.json)

## 算法与证据

每个词按字母位置建立通配模式索引。广度优先搜索逐层推进；对于同层中继续通向同一邻词的不同前驱，累加它们各自的最短路径数。初次找到终点后仍遍历其全部前驱所在的层。每个路径按倒数第二个词分组，利用组的路径数可取出第零和第一条见证，无须枚举全部答案。遍历顺序固定。对于 N 个可用词、长度 L，建立 N×L 项索引，Python 字符串切片使构建的字符工作量为 O(NL²)。每个桶最多 26 个词，搜索仅维护所访词的距离、路径计数与最短前驱。

```sh
sh demo.sh /tmp/lake-first-run
python3 -B -m unittest -v
```

请选择新的输出目录。作者使用 Python 3.12.14 验证十一项测试，含 90 个固定种子小图与独立逐路径穷举比较、7 维二元词图的 5,040 解、从命令行重开编辑、错误输入回滚、无解、一步题的单数措辞及分离导出。增补测试枚举小图中的每个可禁词与每条简单路径，另用一例四条并列五步解的词图验证：禁去共有词后，唯一剩余路线长达六步。示例两份 HTML 已经 Chromium 排版并以 A4 打印到 PDF，每份一页；抽取文字核对得到题页四个中间空位及答案页五次换字。[可重开工程](evidence/demo/lakeside.json) · [多解诊断](evidence/demo/ambiguous.json) · [唯一解诊断](evidence/demo/unique.json) · [谜页](evidence/demo/worksheets/puzzle.html) · [答案](evidence/demo/worksheets/answer.html) · [作者测试](evidence/demo/tests.txt)

## 需求和参考

1. PoopleLadder 的制题页面支持选择词长、难度、数量，打印空梯与另页参考答案。页面的课堂活动建议让学生自制并互验，FAQ 明确存在多种可接受的解答。这给出了分开交付谜页与答案的实际使用场景。这里增加自备词库、固定端点以及逐次修改后验证唯一性的工作流。核读表单、示例答案和 FAQ。[Printable Word Ladders](https://poopleladder.com/printable-word-ladders/)
2. Runestone 教材第 7.8 节使用按单个位置挖空的词桶，对桶内成员建边。这里采用同类索引，在搜索时现场读取邻居，并对最短路径计数。教材本节止于建立词图。核读图 2、正文及 Listing 1。[Building the Word Ladder Graph](https://runestone.academy/ns/books/published/pythonds3/Graphs/BuildingtheWordLadderGraph.html)
3. Stanford CS106B 的题目以 BFS 找到任意一条最短梯，要求验证词库、端点和大小写，并指出多个同长解都可能正确。制题人还需知道是否有第二解，因此这里记录同深度前驱，计数后再选出见证。核读 Program Description、Example Logs、Implementation Details。[Word Ladder](https://web.stanford.edu/class/archive/cs/cs106b/cs106b.1186/assn/wordladder.html)

代码、示例词表的选词组合、版式、测试与导出物为本项目编写。参考网页仅供研究，未复制其中的代码、词表或题页。运行时仅需 Python 标准库（PSF License）。作者排版核验使用 Chromium、Playwright、Poppler；这些工具不随项目分发。项目未单独声明软件许可证。

[独立评审与最终复验](reviews/README.md)
