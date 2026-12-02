# Refrain Press · 回声排印所

把一份诗行初稿编成可朗读、可改稿的闭合潘顿体。写作者可以改一个母行，让两个位置同步更新，也可以为其中一个位置定稿并记录取舍。随项目附三首原创样稿。[《末班饭》](examples/supper.txt) · [Crossing on the Last Token](examples/crossing.txt) · [Small Hours, AM](examples/am.txt)

## 开始写作

需要 Linux 或 macOS、Python 3.9+、UTF-8 终端。本地标准库即可运行。进入本目录，用新文件名保存稿件。

```sh
python3 press.py new draft.json --theme kitchen --seed rain
python3 press.py read draft.json
python3 press.py trace draft.json L2
python3 press.py vary draft.json 2.1 '那粒米，守的是谁的座位？' --why '第二次出现时，让它问出口。'
python3 press.py edit draft.json L2 '一粒米站在锅盖的缺口。'
python3 press.py trace draft.json 2.1
python3 press.py export draft.json supper.html --format html
```

在浏览器打开 HTML，用打印菜单排印。文件名已存在时，导出会提示换名。JSON 是可再次打开的工作稿。用 `rejoin draft.json 2.1` 撤销该位置的变奏，立刻采用当前母行。每次操作都会重新读取文件。

也可将自己的 UTF-8 诗行按引入顺序写入纯文本，每行一个母行。至少四行，行数为偶数，不留空行。四个母行产生两节，八个产生四节。使用 `python3 press.py new draft.json --lines my-lines.txt --title '标题' --language zh-Hans`。第 1–4 个母行排成开篇；每多两个母行就多一个中间诗节；末节回收到开篇的第三、第一行。此工具选用一种西方闭合潘顿体。韵脚与平仄由作者决定。

三套原创主题为 `ferry`、`kitchen`、`radio`。每套八个有先后关系的叙事位置，每个位置有三句备选。种子以 SHA-256 选择各位置的完整句。换种子可改换意象，手写改过的母行自动锁定。可用 `lock draft.json L3`、`unlock draft.json L3`、`reseed draft.json frost` 操作主题稿。手写稿保留作者输入，缺省语言标记为 und。

## 改稿时怎么看出处

`L2` 表示第二个母行；`2.1` 是第二节第一行的位置。母行按身份传递，两个内容相同的母行仍可分别修改。传递关系为上一节第 2、4 行进入下一节第 1、3 行，末节另取首节第 3、1 行组成环。修改母行不改变有意变奏。变奏保留定稿文字、修改时依据和理由，`trace` 同时显示当初的依据与现在的母行。用 `trace draft.json --json` 查看全稿，或 `export draft.json index.json --format index` 交给合作者。

## 验证与创作依据

```sh
python3 -B evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 -B demo.py workshop-output
```

演示保存后逐条重开，完成变奏、全局修改、朗读和导出。使用一个新的输出目录。示例的源诗行及语料均为本项目原创，外部来源只用于研究形式与程序诗实践。

| 参照与查阅范围（2026-12-01） | 观察 | 在此工具中的落实 |
|---|---|---|
| [Academy of American Poets, Pantoum](https://poets.org/glossary/pantoum)，读了诗体说明和标点变奏讨论 | 跨节的第 2、4 行复现；相同文字可因邻句或标点变化改换语气 | 母行身份与局部变奏分存；以朗读稿检查回声 |
| [Kate Compton, Tracery](https://github.com/galaxykate/tracery)，读了 README 的规则与绑定示例 | 同一故事可绑定同一个选择，并独立展开其他位置 | 每个叙事位置选定一句后，所有回声共用母行；不引入外部引擎 |
| [Nick Montfort, Who Grabbed My Gorge](https://nickm.com/post/index.html%3Fp=1802.html)，读了作者对五项再创作的说明 | 替换有组织的词料，会使同一程序形式承载不同场景 | 同一闭合规则承载摆渡、等饭与夜间电台三组独立原创语料 |

项目属于创作表达类。依据是已有诗体实践和程序诗创作实践；是否改善真人工作坊体验仍需邀请写作者评读。最大难点是局部读法和跨节闭合兼容，其次是词料在两次出现时均有诗意。第一项用同形异源、逐节传递、末节闭合及变奏后再改母行验证；第二项提供可独立阅读的三首成稿以便检验。负责人为本批次 P10。核心源码在 `manuscript.py`，命令入口为 `press.py`，语料与输出在 `corpus/`、`examples/`，实录见 `evidence/`。

## 纸稿校对与合并

从[《末班饭》单页 A4 PDF](examples/supper.pdf)可直接朗读。要在文本编辑器里一次改多处，用制表符分栏的工作坊校样。诗行里的空格具有排印意义，请保留。每次向新文件导出，修改 action、reading、reason 三列。

```sh
python3 press.py proof draft.json desk.tsv
# 用文本编辑器修改 desk.tsv，再运行
python3 press.py collate draft.json desk.tsv
python3 press.py collate draft.json desk.tsv --apply
```

| action | 作者的操作 |
|---|---|
| keep | 保持原样。只改文字却忘记选动作时会提示更正。 |
| source | 在 reading 列改母行，所有联动位置随之更新并锁定。 |
| variant | 在 reading 列写该处的读法，在 reason 列写选择它的理由。 |
| rejoin | 保留校样中显示的文字并标记 rejoin；提交时该处重新跟随母行。 |

预览逐个位置列出前后读法。一张校样可以同时修改母行与某处变奏；变奏依据记录为作者校对时看到的母行。同一母行的两项相异全局修改会要求作者先选定文字。工作稿在导出后有变化时，重新导出校样再移植修改。对照[一张已改校样](evidence/collation/revisions.tsv)、[逐行预览](evidence/collation/preview.txt)和[合并后的朗读本](evidence/collation/reading.txt)。

## 阶段实录

* V0 对 2–100 节的闭合传递进行验证，另用同形异源和局部定稿复核母行身份。[原始输出](evidence/v0.txt)
* V1 实际编写中英文主题，生成三首独立诗稿；以多个全新 CLI 进程完成生成、变奏、全局注改、重开与导出。[逐步实录](evidence/v1-workshop.txt)
* V2 独立审查在 Chromium 中发现导出稿四行排成七行，原因是 pre-wrap 同时保留换行和 br。删除合成换行。相同检查由 203px / 七行变为 116px / 四行；PDF 单页含标题和十六行，抽取的全文与 HTML 朗读稿逐行一致。[旧版测量](evidence/v2-print-before.txt) · [修正后测量](evidence/v2-print-after.txt) · [复验脚本](evidence/check_print.py)
* V3 将独立的单行命令扩展为可带去工作坊的整稿校样。新增版本指纹、位置来源核验、相冲突的改稿提示与原子合并。示例同一母行上的母行编辑及局部编辑在一次保存中完成。[回放拒绝](evidence/collation/reapply.txt) · [测试](evidence/v3-tests.txt)

《末班饭》PDF 嵌入 Noto Serif CJK SC Regular 2.003 的字形子集。字体元数据标明 © 2017–2024 Adobe，采用 SIL Open Font License 1.1。诗稿和校对示例由本项目创作。[字体许可](docs/font-license.txt)
