# Footfall Press · 步声诗印

一台给组合诗作者和电子文学课堂使用的英文格律诗印机。作者编写词库、重音和文法，指定每行的格律与整节韵式，然后用一个种子印出可重现的小诗集。随附的原创诗集写同一座船闸的四个瞬间：水流、值班、索具和留灯。

> Beside the wall the ripples glide  
> The keeper checks the gauge once more  
> Against the sky the halyards slide  
> The lantern swings beside the door

[阅读样本《The Lock at Closing》](examples/lock.md) · [查看可编辑的底稿](examples/lock.json) · [查看逐行生成记录](examples/lock.edition.json)

## 印一册诗

进入项目目录，用 Python 3.9+ 运行。只使用标准库，无需安装依赖或连接服务。

```bash
python3 -B press.py inspect examples/lock.json
python3 -B press.py compose examples/lock.json --seed sill-12 --count 3 --out edition.json
python3 -B press.py verify examples/lock.json edition.json
python3 -B press.py render examples/lock.json edition.json --out chapbook.md
```

`inspect` 列出每行在各韵族中的有效权重，样本整节的总权重为 **6,440,280,000**。它包括规则、词条权重以及相同文字的不同推导。预期的 `verify` 输出以 `Verified 3 poems, 12 lines` 开头。Markdown 可以直接阅读或打印。机器版 JSON 另存每个词的词库位置、规则编号、音节区间、分支权重、行与整节序号。缺省 `--out` 时，compose 和 render 写入标准输出。

## 改第一首诗

复制 [示例底稿](examples/lock.json)。在 `lexicon.water_body` 加入 `{"text":"the minnows","stress":"010","weight":2}`，再运行 `inspect`。这会让鱼群成为第一行的可选主语，增加第一行的有效权重。把权重改回 1，仍可抽中，抽中的机会会下降。新底稿须搭配新版本的诗集文件；用新底稿验证旧诗集会报告源指纹不同。

| 底稿字段 | 编辑约定 |
|---|---|
| `lexicon` | 一个名字对应一个词或片语列表。0 表示弱音节，1 表示强音节，按这首诗的读法标记。作为行尾的条目必须有作者命名的 `rhyme` 韵族。相同拼写可列出多个发音版本。 |
| `grammar` | 每个规则有若干有序候选。候选的 `symbols` 引用词库或子规则，使用正整数 `weight`。文法须无环，规则与词库名称各自唯一。 |
| `form.lines` | 每行单独选 `root` 和 `meter`。开头行可以用 water，落笔行可以用 departure。 |
| `form.scheme` | 每行一个大写字母。相同字母共用韵族，不同字母必须选不同韵族。韵族由读音划分，如 `ay` 包括 play 与 sway。允许同一个词在另一行再次出现。 |

支持 1–12 行，最多 8 个不同的韵式字母、12 个韵族、每行 24 个音节。一个底稿最多 12 个规则、每规则 32 个候选、每候选 8 个符号、64 个词库、每库 64 个条目。权重范围为 1–1000。一个种子可以连续印 1–64 首。对象键会排序后计算 SHA-256，列表顺序影响抽样；只改 JSON 缩进不会改变指纹。

## 为什么可以知道抽签分布

给定一个语法推导，其票数为经过的规则和词条权重之积。行内算法按“符号、起止音节、末韵”保存整数权重。词条直接核对重音片段，多个子符号则枚举合法的分隔位置，将左右权重相乘并相加。只有最后一个子符号继承末韵约束。

整节按字母分组。同字母的各行在同一韵族下的权重相乘，一个分配方案的权重等于各组权重之积。再次用动态规划记录剩余字母和已用韵族得到的总权重，保证早选的韵族会为后续行留出位置。按种子用 SHAKE256 产生均匀整数票号，再逆向定位到家族、行、规则和词条。取整随机数时可能重取随机比特；生成过程只沿有效推导走一遍。

零权重有可操作的原因。下面的底稿两行各自能写成，同一韵族却无法分配给两个不同字母。`inspect` 返回 2 并列出冲突字母和仅有的韵族。若某行没有可用读法，提示会标出行号和格律。

```bash
python3 -B press.py inspect examples/impossible.json
```

## 找出能救活整节的单处修改

[两行练习底稿](examples/broken-meter.json) 的第一行要求两个弱音节 `00`，第二行是 in time，韵式为 AA。把第一行改成 `001` 能写出 a low knell，但这两行无法同押。用下面的命令找出一个能印成整节的修改，再把它存成新底稿。

```bash
python3 -B press.py diagnose examples/broken-meter.json --line 1
python3 -B press.py diagnose examples/broken-meter.json --line 1 --apply 1 --out repaired.json
python3 -B press.py compose repaired.json --seed bell --count 1 --out repaired-edition.json
python3 -B press.py verify repaired.json repaired-edition.json
```

报告给出惟一方案：翻转第 2 个音节，得到 `01`，示例行 a chime 与第二行共 60 张票。每个韵族的 `line_mass` 是当前行可用的票数，`other_lines_mass` 是该行以此韵收尾时其余所有行的票数。把两列逐项相乘、再求和，即得全节权重。另试 `python3 -B press.py diagnose examples/impossible.json --line 2`，会得到把 AB 改为 AA 的建议。

诊断在指定行尝试逐个重音翻转、插入或删除一个音节，以及改变该行的韵式字母。位置从 1 开始，插入位置可以在行尾之后。产生相同格律或等价押韵关系的改动只列一次。一个可扫描的末词若缺韵族，报告提供对应词库与条目编号供作者试听、补录。多个地方都需修订时，单处修改清单可能为空。

## 从作者样句学习选词

如果这个版本要更多地贴近领航员的视角，可用作者手写的 [16 行训练与留出样句](examples/pilot-corpus.json) 调整 `worker` 词库。每句仅容许出现一次该库的一个完整词或片语；分词时忽略大小写，库内必须有可区分的词形。训练与留出中重复的句子会被拒绝。

```bash
python3 -B press.py fit examples/lock.json examples/pilot-corpus.json --out pilot.json
python3 -B press.py compose pilot.json --seed sill-12 --count 3 --out pilot-edition.json
python3 -B press.py verify pilot.json pilot-edition.json
```

这里拟合一个有先验计数的分类分布。10 行训练样句依次为 keeper、pilot、boatman 提供 1、8、1 次观测，原来 2、1、1 的权重变成 3、9、2。另 6 行只用来计算每次选择的平均负对数似然，实测由 **1.27077** 降至 **0.87561** nats。这组自写语料专门演示改变人物偏好。调高某个库的总权重，也可能增加包含它的语法分支的权重；请用 `inspect` 看最终诗形的分布。

## 需求与参照

- Davidson College 的电子文学课程要求学生拆解文类，用自定规则及词库重构作品。这里把同一课堂操作落实成可修改的 JSON、小样印制和修订前后的种子复核。课程还包含网页与多模态创作，本工具的交付为文本诗集。[Mark Sample 的课程作业](https://wacclearinghouse.org/repository/collections/textgened/creative-explorations/deconstructing-and-reconstructing-genre-and-form-with-tracery/)
- RiTa 展示了用加权候选和嵌套规则写生成文法。我们同样让作者直接调整候选权重，另为每个有效整节算出精确总权重。RiTa 教程还示范了递归规则，这里限定为无环语法。[RiTa 文法教程](https://rednoise.org/rita/tutorials/grammars.html)
- Popescu-Belis 等以神经语言模型结合显式规则，支持交互式设置诗的形式、主题、情绪和韵式。此处用作者划分的语义词库控制题材，用标注的韵族约束行尾，选词偏好可由作者自己的样句学习。情绪和自动音系词典未覆盖。[LREC 2022 论文](https://aclanthology.org/2022.lrec-1.377/)
- PoeLM 讨论不同重音和韵式下的可控生成。这里使用离散的、作者可数清的推导空间，词汇扩展依赖编辑底稿。适用于对一套小文法的审读与教学。[EMNLP Findings 2022 论文](https://aclanthology.org/2022.findings-emnlp.268/)

以上参照来自实际查阅的公开教程、作业和论文页面。本项目实测的是本地实现。示例词库、所有诗句及训练文本均为本项目自写，不需下载外部数据。音节、韵族和语义搭配依赖作者的听感；程序不会判定真人朗读效果，某些种子也会产生原词复押或意象重复。

## 验证记录

```bash
python3 -B -m unittest discover -s tests -v
```

[行内权重原型与手算反例](evidence/V0.md) · [V1 命令、实测和边界](evidence/V1.md) · [小文法的独立穷举实现](tests/test_inside.py) · [整节、导出与训练复核](tests/test_press.py)

[独立评审记录](evidence/independent-V1.md) · [V2 导出修复与 GFM 读回验证](evidence/V2.md)

[V3 格律诊断实测与近邻穷举](evidence/V3.md) · [实际诊断报告](evidence/broken-meter-report.json)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
