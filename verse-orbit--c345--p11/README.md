# 回文轨道 · 借岸

把手指放在纸上方的小三角。顺时针读「潮磨岸，岸缝影」，到「月泊潮」恰好回家。换一边走，第一句变成「潮泊月」，原先被磨的岸，在最后一句反过来磨潮。每句话的末字已经是下一句话的首字，只印一次。

[打开可打印的 A4 原版](evidence/v3/borrowed-shore.svg) · [查看整页印样](evidence/v3/proof.png) · [纯文字读本](evidence/v1/readings.txt)

![《借岸》七句诗版](evidence/v3/proof.png)

## 亲手出一版

在此目录运行下面这条命令。终端会排出两路全诗，并将一张独立矢量版写入当前目录的 `edition.svg`。用浏览器或 Inkscape 打开，按 A4 纵向、100% 实际大小打印。默认作品只需要 Python 3 标准库，无需联网或安装字体。

```sh
python3 orbit.py
```

给写诗的人留了三个旋钮。种子决定岔路的优先顺序，句数决定走多久，锚点与必含字把路线系在想写的物象上。例如以下命令从窗起步，限五句，同时遇到舟、月。

```sh
python3 orbit.py --seed 14 --length 5 --anchor 窗 --require 舟月 --out window.svg
```

实跑得到「窗含雾，雾衔舟，舟枕岸，岸托月，月浸窗」。原版使用种子 14、七句、锚点「潮」，必含字为空。换种子有时会遇见同一张诗路，密集词表则更容易分出支路。

## 写自己的词表

复制 [vocabulary.json](vocabulary.json)，为新作取一至六字的题目，填入至多 128 条三字句。首尾各是一物，中间为动作。每添一条，都请把动作读两遍，决定两个方向是否都值得收入。例如「舟剪影」像船身把倒影分开，「影剪舟」则像倒影切开了真正的船。

```json
{"title":"泊月","phrases":["潮泊月","月载舟","舟衔潮"]}
```

将上例存为 `mine.json`，运行 `python3 orbit.py --vocab mine.json --length 3 --out mine.svg`。环长支持三至八句；句中三字须各异，每环的物象互异、动词互异，反向同句只录一次。支持基本汉字及扩展 A 区的单个字符。若另添生字，可用 `--font /path/to/font.otf --index 0` 嵌入缺少的字形；TTC 请给相应字面序号。该操作另用 FontTools，补入字形的授权随所选字体。

## 诗如何落纸

把物象当作结点、动词当作边。程序给每条双向边按种子和句子内容生成稳定的 SHA-256 排序，沿无重复结点的路径回溯，在最后一步检查是否返回锚点，并核对必含字。它返回第一条满足约束的路径；不评价声韵、语义或诗的优劣。搜索超过十五万次尝试时返回“仍未确定”，穷尽才报告“无闭环”。保存失败与求解失败都会保住已有版。

排版时把交替的物与动词放在同一环上，读者从三角向左右任何一边出发。中间四十八道岸线的每一扇区均由相应三字句生成，同一套字换了次序，岸线各处的收缩和隆起也随之变化。下方留两种排成行的读法，便于对照。版中只有本地轮廓、路径和纸色；语义说明、词表副本、锚点、种子及两路原文另存于 SVG 的 `metadata#edition`。字模独立于机器的系统字体。

## 三个实际参照

| 查阅的作品与资料 | 本作取法与距离 |
|---|---|
| [大英图书馆 Or 3611《璇玑图》卷](https://searcharchives.bl.uk/catalog/032-003475679) | 馆藏记录说明先给完整字阵，再列由该阵重组的诗。本作也将空间原件与线性读本并列。字阵可从多条路线阅读，本作只追踪一个环及其反向。 |
| [Oulipo 对 Raymond Queneau《Cent mille milliards de poèmes》的约束说明](https://oulipo.net/fr/contraintes/cmmp) | 原作通过不同十四行诗同序行之间的押韵和句法兼容，允许读者独立换行。本作把兼容性缩到共享末字，并加上整环闭合；局部选择会改变以后能走的路。 |
| [印第安纳大学 Lilly Library 的 Mary Ellen Solt《Forsythia》展览与草稿](https://blogs.libraries.indiana.edu/lilly/2023/03/23/selections-from-flora-fauna-mary-ellen-solts-forsythia-in-flowers-in-concrete/) | 馆方逐张列出螺旋、同心圆与植物枝干式草稿。本作取其文字占位就是读法的原则。此处黑字与动作各司一处，中央岸纹由词序推导；就图形与字义的直接结合而言，仍比原作的植物字形抽象。 |

## 验收、阶段与工具

```sh
python3 verify.py
```

验收从正常 CLI 排版，逐字节比较重印件，再按实际轮廓的平面坐标重建左右两首诗，并对照纸面下方的逐字字形。覆盖三至八句、另一种子、更换锚点和词表、无解、越界、无效 JSON、重复边以及失败时保留原件。[实际验证日志](evidence/v1/verification.txt)

- [预定目标和风险](evidence/intent.md)；[V0 的闭环和断链原型](evidence/v0/probe.py)及[当时输出](evidence/v0/output.txt)。V0 需要预先给定边方向，只能在很短的列表上全排列。
- V1 引入双向边、带种子的回溯、闭环约束、印版及独立的字形坐标检查。[输出、检查与已知边界](evidence/v1/notes.md)
- 实测 Python 3.12.14。原版以 FontTools 4.61.1 从 Noto Serif CJK SC 2.003 抽取用字，通过 Inkscape 导出 PNG 印样；Python 生成默认 SVG 只读附带字模。原版的固定输入为 `vocabulary.json` 和 `assets/type.json`，生成代码为 `orbit.py`、`cycle.py`、`press.py`。仓库附作品原版，可独立打开。

## 授权

原创程序采用 [MIT 许可证](LICENSE)。原创诗句、词表、构图、印版及说明由 Verse Orbit contributors 以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供。字形衍生素材单独遵循 [SIL Open Font License 1.1](assets/OFL.txt)。外部馆藏页面仅作研究参照。

## 纸上识别与复印

V2 把种子和纸本版标分开排印。同种子若生成不同的题名或有序诗环，会按规范 UTF-8 序列计算另一枚 10 位十六进制短标，页脚标明句数和环上字数。V3 让每份 SVG 自带的词表可直接复用，运行 `python3 orbit.py --reprint evidence/v1/borrowed-shore.svg --out /tmp/edition.svg` 会重新求解并核对保存的诗环和双向读本，再输出新版纸样。此入口也接受旧版 SVG。默认字模已嵌入生成器，另选字体的项目复印时仍要提供相应字体。

[独立初审、修正与冻结版本复验](review/README.md)
