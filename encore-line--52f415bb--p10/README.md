# 邻声终曲 · Encore Line

在一排街头乐手中选两位相邻者接奏。一位谢幕，胜者第一次留场时换用自己的返场音色。这场演出的节目单写好了谁奏终曲；有些场次还约定两位隔着好几个人的乐手必须亲自同台。你决定下一拍先让谁遇见谁。

**[下载六页单面 A4 游戏册](print/encore-line.pdf)** · [查看实际 PDF 牌页](evidence/deck.webp) · [午夜场逐拍实录（剧透）](evidence/midnight.txt)

![游戏册六页实际渲染缩览](evidence/print-overview.webp)

## 第一次排演

1. 打印游戏册第 1–4 页，沿第 2 页细框剪下八张牌，准备硬币或豆子。每场可复印一张第 4 页，填写开场队列和目标，每拍记所选邻对、留下者、返场音色、剩余队列及指定搭档是否同台。第 5 页是提示，第 6 页是解答，可以另放。手边没有打印机时，可照第 2 页在便签上抄编号和两种音色。
2. 选第 01 场，按 A、B、C、D、E 的顺序排牌，目标是 A 最后独奏。起局不放硬币，以左栏开场音色比较。每拍任选两位当前相邻者。铃胜鼓、鼓胜簧、簧胜铃；同声时左侧留下。
3. 败者离场，其他牌合拢。胜者第一次赢时用一枚硬币盖住开场声部，以后一直用右栏返场音色。比如让 B 与 C 开场，C 的鼓胜 B 的簧，C 改用铃，新的邻对中包含 A 与 C。
4. 最后留下正确的独奏者便完成排练。首演场还要勾选点名的两人确实直接合奏过。目标落空可以还原初始队列重演。再次获胜时可尝试找出另一棵演出树。自拟挑战可先洗牌演一场，把独奏者和实际相遇的一对乐手记下来，再重设牌列。

八场包含四场五人排练及四场八人首演，首演的可胜演出树数依次为 28、9、3、1。无需应用、网络、双面打印或购买配件。已核对 A4 导出与栅格效果，实体打印及人类试玩仍待验证；难度分档依据求解结果。

## 终端演出与复盘

Python 3.10 或更高版本即可在本目录运行。游戏、核验器和单元测试仅依赖标准库。

```sh
python -B game.py list
python -B game.py play 01
python -B game.py check 01 BC AC --save rehearsal.json
python -B game.py replay rehearsal.json --continue-play
python -B game.py replay examples/midnight.json
```

在交互终端输入从左至右的邻对编号，例如 `BC`。输入 `hint` 会查询当前残局的一种可胜首拍，死局会提示撤回。输入 `undo` 可回退，`save 文件名` 保存进度，`quit` 退出。单拍错误不会更改局面。文件记录节目编号与动作序列，重开逐拍验证并重算结果。八张纸牌也可排出自创节目，终端记录支持册中八场。

**同一位独奏者也会输。** 第 08 场中，两种行动安排都留下 C，一种让 F 与 H 直接同台，另一种错过了约定。对照每拍队列即可查出何时失去了见面机会。[成功实录](evidence/midnight.txt) · [遗漏搭档的实录](evidence/missed-duet.txt)

## 找到首次错过的机会

纸上演出结束后，在第 4 页逐行读出“所选邻对”一栏，即可用 `check` 录为存档。也可以直接诊断册中保留的失败演出，再从出错前的局面重新选下一拍。

```sh
python -B game.py coach examples/missed-duet.json --retry my-retry.json
python -B game.py replay my-retry.json --continue-play
```

这份第 08 场记录最终留下 C。诊断显示第 1 拍 AB 仍有解，第 2 拍 DE 首次使 F 和 H 再也无法相遇。DE 之后共有 120 种合法后续时序，其中 5 种仍能让 C 独奏。回到第 1 拍之后，比较六个邻对，只有 EF 还留有一条满足整张节目单的后续。`my-retry.json` 保留 AB，直接续玩即可；存档目的地需是新文件，原演出记录可反复对照。[失败诊断实录](evidence/coach-midnight.txt) · [复练成功实录](evidence/retry-midnight.txt)

对仍有胜机的中途存档，`coach` 比较当前所有相邻组合，列出每种选择之后的可胜时序数和合法时序总数。相同最高数会同时标记。两处独立合奏交换先后会计入两种时序；第 6 页答案的“演出树”会合并这类顺序。

## 核验与版本证据

- **V0** 先实现独立区间求解器。把一段队列分成最后一次交手前的左右两个区间。每区间存可能的胜者和指定搭档是否见过面，子段长度大于一意味着胜者已进入返场。第 08 场共 429 棵树、1 棵成功，取消换声后 0 棵成功。五人第 01 场则从 9 棵减到 2 棵。[探查原始输出](evidence/V0.txt)
- **V1** 将实体规则、固定牌组和逐拍解释器接通，做出单面套牌、八张节目单、可逐层揭示的提示、单独解答页及可保存的终端演出。行动枚举实现用循环克制规则逐拍选相邻牌，重建每条成功轨迹的有序二叉树，再与独立区间求解器的计数逐题对拍。五人每题 24 种行动次序、14 棵演出树，八人每题 5,040 种次序、429 棵树。第 08 场同一棵胜树可排成六种动作次序。[全季原始结果](evidence/campaign.json)
- 实际运行了错误邻对、正确冠军却漏搭档、当前局面提示、失局撤回、成功及存档重开。V1 检查五页 PDF 的 A4 尺寸、文本边界、中文标题墨迹、角色、出场顺序与解答；渲染图来自导出文件。[终端运行记录](evidence/interactive.txt) · [单元测试](evidence/tests.txt) · [PDF 核验](evidence/print-audit.txt)

- **V2** 根据独立试玩指出的纸面交接缺口，将逐拍记录插在提示之前。实际重新打开前后两版 PDF，核对页数、页名及 SHA-256；逐行检查七组填写空位确实留白。另将终场录入实际表格，重新打开 PDF 字节，读回七对编号，得到 C 独奏且 FH 同台。[前后版本](evidence/print-comparison.txt) · [空表](evidence/replay-sheet.webp) · [数字填写示例](evidence/filled-replay.webp) · [纸面记录回读](evidence/paper-roundtrip.txt)
- **V3** 根据存档找出最早无解的动作，报告当时每个邻对可保留的成功时序，导出可重玩的分支。使用评审者先前独立抄录的纸牌规则重新核对 123 个位置，覆盖每场的全部开场、成功／失败示例途中及终局，逐项对照首次无解的拍数、回退位置以及各邻对的总时序、独奏、同台、整单成功四项计数。旧版的 20,256 个完整时序回归亦通过。[诊断校验](evidence/coach-oracle.txt) · [兼容性回归](evidence/v3-rerun-v1-acceptance.txt) · [V1 原独立评审](reviews/acceptance.md)

```sh
python -B oracle.py
python -B verify.py
python -B verify_coach.py
python -B -m unittest -v
```

重新排版时使用 Python 3.12.14、PyMuPDF 1.26.6、fontTools 4.61.1，栅格核验另用 Pillow。预制 PDF 无需这些依赖。Linux 下生成脚本读取 Noto Sans CJK 的 SC 字型及 Liberation 系列；其他位置可用环境变量 `ENCORE_CJK_FONT`（NotoSansCJK-Regular.ttc）和 `ENCORE_LATIN_FONTS`（Liberation 字体目录）指定。

```sh
python -B make_print.py
python -B audit_print.py
python -B paper_roundtrip.py
```

## 参照、选择与差距

- Williams 的《Fixing a Tournament》研究已知胜负关系及指定冠军的平衡淘汰赛安排。本游戏固定初始站位，可产生不平衡的树，首胜改变后续胜负。核验器仅为这套八张牌枚举答案，论文中关于一般问题的复杂性结论有不同前提。[作者原文](https://theory.stanford.edu/~virgi/tournament3.pdf)
- 《The Crew: Mission Deep Sea》规则书用可检查的事件定义各次任务。我们选择“某两人亲自面对面”作为局中条件，使另一种同冠军结局也能失败。参照作品的合作沟通、任务分配与大量任务组合超出这套单人演出的范围。[规则书](https://fgbradleys.com/wp-content/uploads/The-Crew-Mission-Deep-Sea-Rulebook.pdf)
- ThinkFun《Rush Hour》使用一套可重复使用的组件及 40 张附解挑战卡，产品说明列有四个等级。本册围绕同一事件规则打磨八场，给了图形与文字双重音色标记、两个可分开查看的提示和精确胜树数。真实新手分档仍需试玩记录。[出版方介绍](https://ravensburger.com.au/products/thinkfun-rush-hour)

代码、规则文案、八个节目、几何图标和排版为本项目原创，采用 [MIT 许可证](LICENSE)。PDF 内嵌的 Noto Sans CJK SC 与 Liberation 字体子集遵循 SIL Open Font License 1.1。[字体声明](FONT-NOTICES.txt)
