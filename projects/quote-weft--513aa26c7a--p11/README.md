# 引文经纬 · Quote Weft

给英文双离合字谜（double acrostic）编者的排题工具。输入一句原创引文、一串署名首字母和带提示的候选词，选定几题，搜索剩余槽。题纸上每个答案字母都有格号，按号抄回会拼出引文。答案的首字母连起来是署名。

[直接打开空白题纸](editions/shower/worksheet.svg) · [查看另一题的谜底](editions/ember/answer.svg) · [逐格编号键](editions/ember/key.csv)

![After the shower 题纸，经 SVG 实际渲染](evidence/shower-worksheet.png)

## 核心演示

需要 Python 3.10 或更新版本，只用标准库。从项目目录运行。输出目录选一个尚未使用的名字。

```sh
python -B quote_weft.py solve examples/ember.json --unlock A
python -B quote_weft.py make examples/ember.json my-ember --lock A=MAMBA
python -B quote_weft.py check my-ember/edition.json
python -B quote_weft.py export my-ember/edition.json my-ember-reopened
```

第一条松开 A 槽后数得三组解。第二条选定 MAMBA 后，余下三题为 ACHE、SPREE、KEEP。用浏览器或矢量编辑器打开新目录里的 `worksheet.svg`，按 A4、100% 打印，谜底另在 `answer.svg`。给试解者只发题纸。编辑再开 `edition.json` 能复核原稿，`key.csv` 按引文格号列出对应题、题内位置和字母。请用页脚版号配对，CSV 保留完整 SHA-256。

## 比较候选，再选定印哪一版

在六槽稿里解锁 B，编者会看到两套答案。第二套把 B 的 WEATHER 换为 WEIGHTS，并把 C 的 WEIGHTS 换回 WEATHER。输出的 `changes_from_first` 只列出发生变化的题，还附有新题的提示。复制所选项的 `selection` 给 make。同一份稿、同一组锁会复算到同一版。

```sh
python -B quote_weft.py solve examples/workshop.json --unlock B --show 2
python -B quote_weft.py make examples/workshop.json my-choice --unlock B --choose 2.2c3b1ed89d194ec24e7d526a33a9d12c7edd51ba6357d486b97b81db9278110a
python -B quote_weft.py check my-choice/edition.json
python -B quote_weft.py export my-choice/edition.json my-choice-reopened
```

`--show` 可列出前 1–12 套候选，`count` 继续计算整个词库中的解数。每个选择串由候选序号与完整版本摘要组成。改动提示或锁后重用旧选择会触发检查，重新列出候选即可。预算耗尽时只显示已发现的候选，印制须有完整搜索结论。若想看其余方案，可先锁住想保留的词再列出候选。[第二套题纸](editions/workshop-choice-2/worksheet.svg) · [重开后的谜底实图](evidence/v3/reopened-answer.png)

## 写一份自己的稿

复制 [shower.json](examples/shower.json)。`title` 是题纸标题，`quote` 是引文，`signature` 用大写字母，每个字母对应一题。`bank` 的键是答案，值是该词的提示。`locks` 将 A、B 等题号映射到选定答案，如 `{"C":"EIDER"}`。修改提示、署名、词库、引文或题锁后从稿件重新 make。命令行锁仅影响本次求解，实际采用的锁保存在新版 edition 的 draft 中。要以此继续改稿，可导出其中的 draft。

```sh
python -c 'import json; print(json.dumps(json.load(open("my-ember/edition.json"))["draft"],indent=2))' > revised.json
python -B quote_weft.py solve revised.json
```

为适配单页小题，支持 1–6 槽，引文至多 64 个可打印 ASCII 字符，词库 1–128 词，每词 1–14 个大写英文字母。标题上限 36 字符，每条提示上限 64 字符。空格、大小写和标点保存在稿件中，题纸只为 ASCII 字母编号，答案回填以大写呈现。每个候选词最多使用一次。含多个相同字母的词照常使用。候选库由编者提供，工具不联机取词。

`solve` 的 `remaining_after_locks` 是扣除锁词后尚需消耗的字母。相同首字母的槽是不同的题，交换答案计作另一解。若存在多解，make 采用搜索先找到的一组。需要指定选项时可传入 selection，或锁住相应槽。状态与退出码如下。

|状态|码|含义|
|---|---:|---|
|solved|0|已穷尽给定词库，count 为确切解数。|
|unsatisfiable|1|库存短缺、没有合适的候选，或确已搜尽。|
|输入或存档错误|2|查看 stderr，可修正字段、锁或目标路径后重试。|
|budget|3|达到状态预算，count 仅为已知下界。可提高 --budget，或锁定更多词。|

默认预算 20,000，最高 250,000。make 只对完整结论导出，同名目录会被拒绝。反例可手算。运行 `python -B quote_weft.py solve examples/shortfall.json`，引文 A TEA 中没有 X，B 锁为 AX 立即多用一个 X。将正常稿件的预算设为 1 会得到独立的 budget 状态。

## 核心验证

```sh
python -B verify.py
python -B verify_layout.py
python -B verify_selection.py
python evidence/v0/probe.py
sha256sum -c evidence/v0/SHA256SUMS
```

[原始验证结果](evidence/v1-verification.json) 记录两份题纸的格数、版号、改锁后答案、反例和预算边界。测试用 seed 7112 生成 100 个小词库问题，用笛卡尔积独立穷举解数，再从导出的 CSV 反填引文与答案，解析两种 SVG 的格号及答案字符，重开导出并逐字节比对。纸张以 Inkscape 渲染做屏幕检查；独立初审试读过首份四槽纸样。实体打印与外部读者盲解尚未测量。

## 设计依据与已有工作

专业制谜者描述了选引文、反复修正答案表、编提示、试解的具体工序。这里集中处理其中可机械核实的约束，编者保留选词与提示写作权。网页只作为流程参照，作品中的引文、提示、排版与代码均自行编写。

- JGames Creator 展示引文字母库存和试填余槽的操作，本工具将锁题与剩余库存写入可复制的搜索报告。[JGames Creator](https://www.jgames.com/crostics/creator.html)
- NYT acrostic constructors 叙述拟定答案、回改与测试，提示修改会影响已编好的题。本工具把编辑内容和编号绑定至同一版号。[作者访谈](https://nytacrostics.com/about-us/)
- Sue Gleason 建议锁定长答案并留意过剩的字母，示例保留一题可切换的锁用于检验这一工作流。[制作指南](https://www.doublecrostic.com/guidelines.html)

同库的 lacuna-folio 以删词写诗，mirror-verse 逆读词素，ink-census 处理有限字模。引文经纬另外要求全句字母逐实例耗尽，同时满足竖读署名，再将题面和题号绑定。搜索先固定锁词，按候选数递增分配槽，以深度、剩余字母计数和已用答案集合记忆化。编号阶段为同一个字母的不同出现位置建立队列，以版本哈希确定取号次序。

示例可随本项目自由打印、修改及再分发。选词时参考了开发机的美式英语 Hunspell 词表来找可匹配组合，发行物只含手选的普通词与原创释义，运行不依赖该词表。引用网页及其内容归各自权利人所有，未复制其题目。软件与自编材料按 [MIT 许可](LICENSE) 使用。

## 六槽纸样

[Workshop margins 空白题](editions/workshop/worksheet.svg) · [谜底](editions/workshop/answer.svg) · [印刷边界实测](evidence/v2/geometry.json)

这份稿来自独立评审的六槽排版测试，四行引文包含 54 个字母。长题的填写格保留 35 个画布单位高度，全版仍为一张 A4。运行 `python -B verify_layout.py` 可检查普通六槽、极端长提示及重新导出的纸面。[原始测试稿与说明](reviews/independent-v1.md)
