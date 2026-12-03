# 藏脊诗排字台

**Soundings · 测深记**是一页从夜班渡口手记里抽出的诗。横读每行留下的物件和动作，竖读大写字母得到 LANTERN。约束诗作者可以把自己的英文原稿换进去，试读其他合法版本，逐行换词，再留下能带走、能核对的定稿。

```text
belLhouse
  wArms
 riNgs
 weT
 shEll
   Receipt
 peNcils
```

直接读 [带出处的独页成品](examples/soundings.txt)，或打开 [原创手记](examples/night-ledger.txt) 对照。代码与示例按 [MIT](LICENSE) 发布。Python 3.9+，仅用标准库。在支持硬链接的本地文件系统中保存。以下命令均从本目录运行。

## 作者的一次排字

```sh
python3 spine.py read examples/night.score.json
python3 spine.py verify examples/night.score.json --source examples/night-ledger.txt
python3 spine.py compose examples/night-ledger.txt LANTERN my-choice.json --edition 3368 --title 'Soundings'
python3 spine.py choices my-choice.json 3
python3 spine.py revise my-choice.json 3 92 tin-draft.json
python3 spine.py export tin-draft.json reading.txt
python3 spine.py export my-choice.json proof.txt --notes
```

创作时显示当前版本及合法总数，省略版次从第 1 稿开始。此原文在 100% 规则下有 4494 种选词和标字组合。作者选了第 3368 稿，留下从钟楼到铅笔的七个词。版次依末行标字位置、再依倒数第二行位置排序。若更喜欢金属碰响的意象，可以把第三行的 riNgs 改成 tiN。choices 列出两侧仍能接上的词及其标字偏移，星号标出当前选择。以上 revise 只改变第三行，并另存一稿。分发 reading.txt 可供等宽字体朗读，proof.txt 给校对者，JSON 内含完整原文，换台机器仍可重开。分享 JSON 前请确认你能分发整份原文。

## 50% 与 100% 怎么数

对相邻脊字 A、B，把第一行大写 A **之后**和第二行大写 B **之前**实际排入诗的字符接起来。50% 禁 B。100% 同时禁 A 和 B。端点大写字本身不参与检查，首行第一个脊字之前、末行最后一个脊字之后自由。相邻重复脊字只禁同一种字母。只有入选的词进入诗，跳过的原文不会制造违规。每行来自一个完整词，原文词位严格递增，一个词只能入选一次。

手算例子：原文 `a ab`，脊字 AB。排成 `A / aB` 时中间留了 a，因此 50% 成功，100% 在第 2 行无解。验证列明每个间隙左右两段和禁字集合。换用 `--rule 50` 即可创作半格版本；更换规则会重新计算整条脊。

## 校样与边界

- 原文是 UTF-8。英文词包括内部撇号（直或弯）和连字符。由非 ASCII 字母组成的词整体跳过。数字及标点通常分开词，如 `B2B` 产生两个 B。脊字接受 1–128 个英文字母，可插空格。显示将非脊字转小写，原文大小写完整保存在 JSON。
- `[start,end)` 与 `@anchor` 按解码后的 Unicode 码点从 0 数起，CR、LF 各占一个位置。行列从 1 数，LF 换行。SHA-256 对原始 UTF-8 字节计算。校验能发现偏移、禁字、顺序和原文不符。嵌入式散列用于比对内容，原稿真伪需由作者确认。给 `verify --source` 可与另存的原稿核对。
- 无解会指明首个不可达的脊字及最长可排前缀，以非零码退出，不写半成品。求解器枚举所有可达**标字位置**，每层按原文词位累加可用前驱的方案数；逐层反选能定位某一版，无需逐一生成所有诗。内存随储存的可达标字位置数增长。
- 相邻选词之间原文的标点和空白不会写入诗。此版仅排中心词，词内部以外的翼词尚不能添入。长篇多语言分词、图形乐谱及音频演奏在本工具的范围之外。

## 为什么做这个工具

参照亲阅于 2026-12-02，需求依据来自公开创作练习和工具说明。Al Filreis 的课堂作业要求以自己的姓名穿读所学诗，他实际生成十节并挑出末三节，也记录了输入网页时误选标记代码的问题。由此推断，选稿、保存净文本和带同学回到原稿核对都是这项练习中的具体需求。[课堂作业及作者示例](https://writing.upenn.edu/~afilreis/88v/mesostomatic.html)

| 查阅参照 | 参照做法 | 本作的取舍与差距 |
| --- | --- | --- |
| [Penn Mesostic Poem Generator](https://mesostics.sas.upenn.edu/) | 区分 50% / 100%，可调翼词稀疏度。页面收录 Cage 追查页、行、列后增删翼词的自述。 | 沿用区间禁字，逐项给出原文件行、列与偏移。初稿只排中心词。 |
| [McCabe Mesostomatic 的教学实例](https://writing.upenn.edu/~afilreis/88v/mesostomatic.html) | 选自己的名字和网上作品，生成多节，再从结果里选稿。 | 用稳定序号选稿，内嵌文本以免链接变动。没有在线抓文与自动多节编组。 |
| [David Bellows · Platonic Music Engine](https://www.platonicmusicengine.com/mesostic.html) | 支持线性或随机起点、翼词与标点规则，可排标准、Merce 和 Cantos 三种版。 | 采用单向原文与等宽单脊排版，保留逐间隙证据。没有随机字体与多种图形记谱。 |

## 阶段实证

```sh
PYTHONDONTWRITEBYTECODE=1 python3 evidence/v0.py
PYTHONDONTWRITEBYTECODE=1 python3 evidence/workflow.py
```

- **V0 · 禁字与全解。** 实现有序动态规划。独立枚举器直接组合原词和标字位置，覆盖重复脊字、同词多位置、两种规则、有解与无解；896 组逐一比对所有版次。[枚举器](evidence/v0.py) · [原始输出](evidence/v0.txt)。V0 只验证选词算法。
- **V1 · 交付作者手记。** 加入可重开工件、逐行换词、散列与偏移检查、朗读版和校样导出。端到端测试创作、换词后保留原稿、移走原文后重开、禁止覆盖、源文件和锚点被改、CRLF 与多字节前缀、无解不产生文件。[验收脚本](evidence/workflow.py) · [实测输出](evidence/v1.txt)。此版中心词之外尚无可编辑翼词。
