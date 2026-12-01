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
