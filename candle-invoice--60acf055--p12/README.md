# 灯芯账 · Candle Invoice

在六夜里经营一间蜡铺。掷出一大一小两颗骰，把大的押在燃线上，也就把小的留给蜡库。客人在约定的燃线刻度来领货；错过了，尾款拿不到，还要赔两枚钱。

**开局**　取两枚六面骰和铅笔，单面打印一张 A4 店账。首次建议用渡口蜡铺（第 1 页）。三家店各占一张；说明书第一页足以学会，第二页是一局可以遮住后文逐夜跟玩的说明谱，第三页可单独打印，练习用末夜的 36 个结果比较交单与等单。[三店空白账页](print/shop-ledgers.pdf) · [玩法与说明谱](print/rulebook.pdf) · [三张结业账页](print/closed-ledgers.pdf)

![渡口店账实页](evidence/ledger-ferry.png)

## 开门与关柜

1. 燃线从 0 起步。记下页首初蜡，先看六张订单的窗口、用蜡、收款和逐夜损额。此时只知道本夜掷出的点数。
2. 选一颗作燃骰，把点数加到燃线；另一颗点数加入库存。同点只有一种分工。只看最终落点，窗口两端均可交付。
3. 入库后蜡够且窗口正开，可交一张尚未签收的凭单，也可等。签收框写夜号，从库里扣除用蜡。
4. 余蜡按本夜损额熔化，最多熔到零。填结存，它是次夜的起始库存。六夜走完再统一清账。
5. 净收 = 已交订单收款合计 − 2 × 未交张数。剩蜡无残值，未赶到的订单也赔。达到 15 枚可续租，净收越高越好。

| 店账 | 蜡铺的难处 | 初蜡 | 六夜损额 |
|---|---|---:|---|
| 渡口 | 河岸的交货窗连成一线，提前赶船会耗尽备蜡 | 2 | 1、1、1、1、1、1 |
| 后台 | 零损换景夜夹在高损夜之间，昂贵的灯排靠备料 | 3 | 1、0、2、0、2、1 |
| 抄经 | 小单和高价长单争用同一批蜡，清晨的落点很重要 | 1 | 0、2、0、2、0、2 |

## 数码开局与原局复核

Python 3.10 以上，无运行依赖。每次接受一个决定才掷下一对。可固定种子，也可略去种子随机开局。存档路径须为新文件。输入如 `5 A` 表示拿 5 作燃骰并交 A，`5 -` 表示等。

```sh
python -B wick.py play ferry --seed 264 --save my-ferry.json
python -B wick.py replay examples/ferry-play.json --ceiling
python -B wick.py play theatre --table --save my-paper-game.json
python -B wick.py play archive
```

`examples/*-play.json` 是三次逐夜交互的实际选择，可另存后改写 `choices` 来复演分岔。`--ceiling` 在结账后公开全串才计算最高净收。桌上实骰可用 `--table` 逐夜抄入；完成后生成相同格式的记录。三个店铺、订单与插画均为原创虚构。

| 已玩记录 | 骰种子 | 收款 | 违单费 | 净收 | 事后全知上界 |
|---|---:|---:|---:|---:|---:|
| 渡口 | 264 | 33 | 2 | 31 | 31 |
| 后台 | 118 | 23 | 6 | 17 | 27 |
| 抄经 | 73 | 28 | 6 | 22 | 28 |

渡口第 3 夜，燃线 8、蜡 4，骰为 2 与 5。拿 2 慢行可把 5 收进库里，交栈桥风灯后还剩 2。第 4 夜恰好相反，两种分工交 D 后都熔到零，拿 3 却能比拿 2 多走一格，随后才赶上末班渡船。在同一串后续骰上，两夜各自择小／择大的事后上界分别为 31／23 和 23／31。后台实局比上界少 10，保蜡慢行也有代价。[逐夜账本](evidence/cli.txt) · [分支重算](evidence/branches.txt)

## 续租，还是多赚几枚？

最后三夜可在输入决定时键入 `?` 查看按平均净收选择的结果，或键入 `?租` 比较续租率。两种目标平手时取另一项较高者。每个候选行动后的分数统计都假设往后的你会继续追求所选目标，看到下一掷再决定。第 4 夜尚有 1,296 种未来骰串，第 5 夜有 36 种，第 6 夜所有点数都已揭开。

新局后台第 4 夜出现了真正的取舍。烧 1 交 C 可得最高平均净收 19.55，续租率 77.5%；烧 1 等待，并在以后继续保证续租，平均净收 17.48，续租率升至 98.2%。作者选等。第 5 夜见到 4、1 后，再等就一定能凑到订单 D。最后掷出 2、5，实结 15，刚好续租。[完整决定](examples/loft-return.json) · [按原选择复演的终端实录](evidence/loft-return.txt) · [桌面概率练习](evidence/odds-lesson.png)

```sh
python -B endgame.py examples/loft-return.json --night 4 --goal lease
python -B endgame.py examples/loft-return.json --night 5 --goal coins
```

算盘只读取指定夜的当前骰、以前的选择和店铺数据。也可只提供前五对骰与前四个选择来算第五夜。计算假设两枚普通公平骰独立，未给实物骰做偏差校验。它把每个下一夜可能揭开的骰面分别考虑，在当夜可选行动中取最优，再按概率汇总。另一个 `replay --ceiling` 是预知已经记录的整串点数后才能拿到的上界，两种数字回答不同的问题。

## 验证与编辑

```sh
python -B probe.py
python -B -m unittest -v
python -B branches.py
python -B audit.py --seeds 192
python -B audit.py --seeds 192 --csv
```

三种只见当夜骰的策略分别固定择小、固定择大、优先收当夜最高款。三者均以当夜最高收款选单，平手保蜡，再平手才快走。每个种子在三家店和四种算法之间共享骰串。事后上界知道全部六夜，只作为该串可实现的天花板。前述三种策略在渡口的样本中位数为 19、11、22.5；上界中位数 25。192 个种子的比较支持慢走常常有利；它仍有严格劣于快走的局面。样本不能代表真实玩家的胜率。[三铺分布、四分位与续租次数](evidence/balance.txt) · [576 行原始成绩](evidence/paired-scores.csv)

编辑店铺参数用 [shops.json](examples/shops.json)。每张凭单依次为代号、品名、下限、上限、用蜡、收款。现有版式每页容纳六单，窗口图横轴 0–30。改规则或订单后请另存原例并重走说明谱，确保例局仍合法。

阅读发行 PDF 无需字体安装。重建出版物需要 Python 3.10+、PyMuPDF 1.26.6、fontTools 4.61.1 和 Debian 的 `fonts-noto-cjk` 字体包。脚本将 Noto Sans/Serif CJK SC 的使用字形转为内嵌 TrueType 子集，并将实际 PDF 页渲染成 PNG。字体著作权为 Adobe（Sans 2014–2021，Serif 2017–2024），依 SIL Open Font License 1.1 使用。[字体许可](print/OFL-1.1.txt)

```sh
python -B make_print.py
python -B check_print.py
```

纸面核对覆盖三份六夜账、A4 页面框、字形和边距。手抄校样按局逐夜录入 CSV，测试逐格对照程序复演。PDF 在屏幕上按实际页渲染并查看，未做实体打印机打样。[纸账抄录](evidence/paper-register.csv) · [九页印前检查](evidence/print-v3.txt)

## 三个规则参照

- 《Can't Stop》把四颗骰组成两组，并让继续掷的风险落在临时进度上。这里把“赌一下”缩成一张订单该不该放过，账上保留可追溯的损耗。[Eagle-Gryphon Games](https://www.eagle-gryphon.com/products/cant-stop-1)
- 《Ganz schön clever》把比选中点数小的骰送上银盘，选择会改变可用骰池。灯芯账让另一颗骰全部变成蜡，选骰的代价可以用一个数量读出。[Schmidt Spiele 英文规则](https://www.schmidtspiele.de/files/Retail/72dpi_PNG/88198_That%27s_pretty_clever_GB.pdf)
- 《Sagrada》把色值、点数与相邻限制直接画在窗格上。店账的红色区间与印刷数字并列，窗口可按落点核对；至于是否付得起，还需看本夜入库。[Floodgate Games 原版规则](https://floodgategames.com/Sagrada/Sagrada-Rules-Floodgate-Games-SA01.pdf)

P12，批次 20261201-60acf055，负责人 `/root/p12`。独立复核与后续迭代按版本记录。[迭代与验收](iterations.md)
