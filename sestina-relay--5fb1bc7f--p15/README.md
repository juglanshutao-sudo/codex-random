# Sestina Relay · 六节诗合稿台

两个人从同一份底稿分头写诗，见面时怎样决定哪个字留下？Sestina Relay 按固定格位对照共有底稿与两份署名分稿。词尾、收束式或同一行出现异写时，编辑者能看见三个原文，选择其一或写第三种。它适合把 UTF-8 文件寄给搭档的诗歌工作坊。核心工具仅需 Python 3.10+，离线运行。

**先读作品**　[《Inventory at Low Water》两页 A5 印本](evidence/v2/short/reading.pdf) · [全文](examples/edition/manuscript.txt) · [可重开归档](examples/edition/session.json)。这首原创英文六节诗写一座停航渡口的最后一次清点。Nell Ward 和 Kit Vale 是演示里的两位虚构署名。两份独立分稿包含真实诗句和互相牵连的改词，均随包提供。

## 五分钟走一次合稿

进入含 `relay.py` 的本目录，在终端运行下列命令。用尚未存在的输出文件、目录名，避免侵占上一轮。

```sh
python examples/rehearse.py my-relay
python relay.py show my-relay/edition/session.json I.1
python relay.py status my-relay/edition/session.json
```

第一条从三份源文件开始，以相反作者次序收稿，试着过早定稿，选取一行、撤销后重新选择，解决四格异写，修正三行旧词尾，定稿后重开核对五份导出物。打开 `my-relay/edition/reading.html` 即可读诗或打印。现成实录见 [CLI 记录](evidence/v1-run.txt)。初始四格分别是 `word.A`、`envoi.profile`、`I.1`、`VII.1`。定下 bell 后，II.2、IV.5、VI.6 仍写 horn，编辑者须回到原句作判断。

## 带自己的搭档使用

**发稿。** 六个英文词依次对应 A 至 F。下例将第一至三节分给甲，第四至六节分给乙。两人都能写收束节和形式方案。在底稿中预填某些行也可以，先编辑 `fields`，保存后再分稿。所有词和诗行以一个 JSON 字符串保存。

```sh
python relay.py new base.json --title 'A Crossing' --author '备稿人' --words bell mud glass rope salt light
python relay.py deal base.json left.json --author '甲' --parts plan I II III VII
python relay.py deal base.json right.json --author '乙' --parts plan IV V VI VII
```

**分头写。** 每位作者只需要自己的 JSON。用普通文本编辑器改 `entries` 的值，或用下面命令逐格写。草稿的 `guide` 列出原始词尾、每节次序和收束式。词尾取舍只改 `entries.word.A` 等对应值。空字符串表示主动清除该行。编辑过程中应保留 `baseline` 指纹与作者名。丢失或留空整份分稿都会另外影响导入，建议保留原文件。

```sh
python relay.py write left.json I.1 'They give me a box for the ferry bell.'
python relay.py write right.json IV.1 'In town the museum has no use for salt.'
```

**合稿。** 汇集同一轮的底稿和交回的两个文件。也可从随附完整示例开始，自行尝试下面各条。编者称谓是裁决记录的一部分。

```sh
python relay.py merge base.json new-session.json left.json right.json
```

直接试用随附的完整示例如下。

```sh
python relay.py merge examples/baseline.json table.json examples/nell.json examples/kit.json
python relay.py status table.json
python relay.py show table.json VII.1
python relay.py resolve table.json VII.1 --editor '主编' --author 'Nell Ward'
python relay.py undo table.json
python relay.py resolve table.json VII.1 --editor '主编' --base
python relay.py resolve table.json VII.1 --editor '主编' --text 'One boot of mud. One thumbprint made of salt.'
python relay.py status table.json --json
```

每次 `undo` 撤回最近一项仍生效的人工裁决；`show` 可查看该格的有效和撤回记录。对已经自动采用的格位也能使用 `resolve`。例如确定 bell 后，直接给 II.2 写入修订值。文件级交接允许多次导入完全相同的分稿，也允许两人同时提交完全相同的修改；后者的该行保留双署名。相同署名下出现两份相异文件时会报错，先向作者确认应提交哪一份。删掉 `entries` 中的键代表此次未提交该格，清除诗行须保留键并填空字符串。

**定稿与再版。** 当 46 格全部已取、形式检查全部通过，运行 `python relay.py publish table.json first-edition`。随后可从 `first-edition/session.json` 继续撤销或编辑，以及从 `first-edition/baseline.json` 向下一轮作者分稿。新一轮继承定稿和逐格署名。保留上轮的 `session.json` 可查上轮所有异稿。归档还包含 `report.json`、`manuscript.txt`、`reading.html`。新的输出目录须尚未存在。两个 `resolve` 进程争用同一文件时后到者会报锁错误，可稍后重试。

## 一次看完某个词尾的来路和去处

如果选 bell 替代 horn，编辑者需要看清用了哪份来稿、邻行说了什么，以及哪些收束位随方案改变。在共享底稿上写出两个版本并解决四个初始争议后，运行以下命令。第一条命令生成尚有三处旧尾词的样例会话。

```sh
python examples/collation_case.py editor-pause.json
python relay.py collate editor-pause.json word.A
python relay.py collate editor-pause.json envoi.profile --format json
python relay.py collate editor-pause.json word.A --format html > proof.html
```

打开 [示例对校本](evidence/v3/word-a.html)。A 在当前定稿关联七格，另两格在其他版本的收束式中曾绑定 A。校样依原诗顺序列出九格，每格对照底稿、Kit 稿、Nell 稿及当前采用版本，附各自词义务、署名、人工裁决者、同节邻行。未提交该格、提交空行和未裁决分别标明，可追溯两位作者原文。II.2、IV.5、VI.6 的末词仍为 horn。运行 `resolve` 改写原句后，重新生成对校本即可读到新状态。HTML 是当前会话的一次快照，可通过页首格号用键盘或鼠标跳至相应原句。命令读取会话；所有修改均通过 `resolve` 完成。

```sh
python examples/verify_collation.py my-collation-proof
python examples/pagination_fixture.py my-pagination-proof
```

第一条复现从三处待修到零处的过程，核对每行原作者、改写者及旧稿，再次打开后对校结果一致。第二条建立长短两份定稿及重开文件。参见 [修订前后记录](evidence/v3/after-run.txt)、[长稿实印](evidence/v2/long/reading.pdf) 与 [长短稿最终核对](evidence/v3/final-pagination.txt)。

## 形式规则与取舍

|格位|约定|
|---|---|
|word.A 到 word.F|每个值为一个完整词，六词经 Unicode NFC 和大小写折叠后应互异。|
|I.1 到 VI.6|依次为 ABCDEF、FAEBDC、CFDABE、ECBFAD、DEACFB、BDFECA。每一行的最后一个完整词须等于该字母绑定的词。|
|envoi.profile|三种可选配对为 BE-DC-FA、FB-DA-EC、AB-CD-EF。每对左字母出现在行内，右字母位于行末。这三项是此工具提供的写作约定。|
|VII.1 到 VII.3|逐行检查配对。行内词须以独立词出现在末词之前，无须固定在中点；顺序颠倒会得到两个位置诊断。|

词元由 Unicode 字母、数字和内部撇号、短连字符组成。直弯撇号和 Unicode 短连字符按声明归一。末尾引号与标点均可保留，`BELL!”` 匹配 bell，`doorbell`、`dinner-bell`、`bell’s` 均不能满足 bell。诊断依据已有的词位信息，未裁定的词和收束式会暂缓相关检查；接受所有候选后应再运行 `status`。程序保留原文字面拼写，不会因折叠而合并两种确实不同的诗句。双改同格且文字不同会送人工裁决，即使差别只有一个空格。

英文及显式分词的语言适用。连续中文、日文的语义分词、多词词尾、音韵或创作质量评价不在本版范围。每轮至多两位独立来稿作者，更多作者可从前一轮定稿再次发稿。署名由参与者填写，无身份认证。印刷时每页右下角标物理页码，侧栏格号定位换页处。长行可以换行。已核对 Chromium 156 的两页短稿、三页长稿；其他浏览器对 CSS 页边距框和物理页码计数器的支持尚未实测。同步网盘的异步复制和跨机器分布式锁尚未实测。

## 参照、需求与授权

|资料|观察及本作差距|
|---|---|
|[Lunch Bag Sestinas](https://poets.org/text/lunch-bag-sestinas-writing-collaborative-poems)|课堂通过分发并收回材料开展合写。这里把交接落在离线文件、格位和署名上。文中的课堂经验支持合写需求，尚无本工具在真实班级使用的观察。|
|[Academy of American Poets · Sestina](https://poets.org/glossary/sestina)|六词轮换与短收束节提供形式依据。此版供三种写作配对，固定 6×6+3 格；其他传统和自由变式须扩充规则。|
|[The Confessions of a Sestinas Editor](https://www.pw.org/content/confessions_sestinas_editor)|编辑讨论重复、变体与写作自由。本工具保留异文并允许编辑者自行写定，正式导出的形式门槛会排除刻意破格的稿件。|

三项参照的调查日期和范围见 [research.json](research.json)。稿件、示例、排版和源码均由本项目原创；资料只作为机制和需求依据。核心与 HTML 不加载第三方素材、联网服务或字体文件；渲染使用系统字体。源码使用 MIT 许可，原创诗和印本排版采用 CC BY 4.0，详见 [LICENSE.txt](LICENSE.txt)。

## 复验与维护

```sh
python v0/spike.py
python -B -m unittest discover -s tests -v
python examples/rehearse.py another-new-directory
```

重新制版可用浏览器打开导出的 HTML，选择 A5、100% 比例及打印背景，关闭浏览器页眉页脚。开发者取证另需 Playwright、Chromium、PyMuPDF；运行 `python examples/render.py examples/edition print-proof` 会生成 PDF、逐页 PNG、1120×900 和 390×844 的屏幕截图。四种版式速写可用 Pillow 和 DejaVu/Liberation 系统字体重画，见 `examples/layout_studies.py`。核心复验不依赖这些图形工具。

- [V0 目标与反例](v0/目标.md) · [V1 历程与排版查验](HISTORY.md)
- [三方归并及校验实现](src/relay.py) · [终端命令](relay.py) · [印本生成](src/edition.py)
- [12 项自检实录](evidence/v3/selftest.txt) · [印本第一页](evidence/v2/short/print-1.png) · [第二页](evidence/v2/short/print-2.png) · [V1 独立评审](reviews/craft.md)
