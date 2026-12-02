# 打烊之前的两张嘴

面馆明早要刷门框。关店的人擦去玻璃上的「汤」字，迟来的客人带着一截铅笔，要把旧门框上的身高线带回床边。两个人把一根筷子留到了打烊之后。

**双人朗读，三场，约一分四十三秒。** 从[三页总谱](edition/standard/full.pdf)读起，或把[关店的人](edition/standard/A.pdf)和[迟来的客人](edition/standard/B.pdf)各印一份。两张分谱都是 A4 单面，一人持一张即可演完全剧。采用实际尺寸打印。

## 开场

1. 商定读原谱或变奏，两人使用同一版。店轻叩四拍作为预备，下一拍开始。每分钟约 72 拍，每个短句可以在给定的拍长里自由轻重、停连。
2. 看自己的分谱，每场从左段读到右段。三位数是全剧起拍，句后的数字是这句话占的拍数。不同台词遇到同一拍，各自开口。
3. 底色栏中，标「发令」的人说出提示词，标「听令」的人听。词落下后，两人共吸一拍，再一起说大字。若有一人走丢，先说「停」。店报一个会合号，客复报同号；双方找到纸上的那一栏，再由指定的发令人重说提示词。场与场之间可互相点头，再开下一场。

## 改换读法

| 想听什么 | 打开哪一份 |
| --- | --- |
| 单独读收店的那一晚，或看客人带走什么 | [店的声部](edition/standard/A.txt) · [客的声部](edition/standard/B.txt) |
| 横看同拍的两种记忆 | [并列本](edition/standard/parallel.txt) |
| 依起拍读全剧，共读句只出现一回 | [交错本](edition/standard/interleaved.txt) |
| 慢练或追回某个入口 | [逐拍排练本](edition/standard/beats.txt) |
| 先听客人说起那道长线，再听见洪水 | [变奏总谱](edition/variation/full.pdf) · [店](edition/variation/A.pdf) · [客](edition/variation/B.pdf) |

变奏「先见水痕」只改变第二场会合 04 的发声顺序。原谱第 60 拍先听见店里的水，第 65 拍才出现客人的头顶。变奏先让手指沿着那条痕迹走，再让水漫进记忆。两版仍在第 79 拍合说「水也有一道」。

## 从听到的一个词接回来

另印一张[伙伴练习页](edition/standard/practice.pdf)或[变奏练习页](edition/variation/practice.pdf)。发令者任挑一格，只念朱色提示词。另一人拿自己的分谱找位置。两人对号、重说提示、吸一拍、齐读，听令者再接上自己的下一步。遇到最后一格，两人一起收声。两人交换纸张，可各练三处。

也可以在终端按听到的词定位。以下第一行从店听到「这道长」的地方接入，第二行从双方确认的会合 04 一直排到终场。两种计数并列，左边从重说提示的第一拍起算，右边仍对应纸上的全剧起拍。提示不完整或改稿后提示重名时，程序提示对号。
    
```sh
python -B pickup.py --role A --heard 这道长
python -B pickup.py --role A --number 04 --through
python -B pickup.py --role B --variant --drill --seed 1
```

听令练习只抽选该角色会听到的三句。回答会合号及齐读句，例如 `3 别让纸滑`。输入 `?` 可以看答案，接错可原题重试。原谱和变奏在会合 03 后有不同接法，客在第 60 拍分别休五拍或直接说出「我头顶那根线」。[一次实际命令行排练](evidence/v3-practice.txt)

## 编辑与复现

直接使用 PDF 和 TXT 文件不需安装软件。命令在本目录运行。核心走谱只用 Python 3.10+ 标准库。印刷构建在 Python 3.12.14、PyMuPDF 1.26.6、fontTools 4.61.1 和 Debian 的 fonts-noto-cjk 下验证。默认字体目录是 /usr/share/fonts/opentype/noto，可通过 CJK_FONT_DIR 指定同名宋体、黑体 TTC 所在目录。

```sh
python -B rehearsal.py --read beats
python -B rehearsal.py --variant --read parallel
python -B -m unittest -v
python -B print_score.py --out /tmp/closing-edition
python -B verify.py --edition /tmp/closing-edition --images /tmp/closing-previews
```

在 [score.json](score.json) 的副本里编辑原作。每场的 A、B 各写两段。段内每行由拍长和台词组成，留白写作 `[4, null]`。在两份分谱的 together 字段同时修改共读句。anchors 数组规定会合顺序、发令的人、公开提示词及拍长。段落的短声部会自动补休到同一拍，再接发令、吸气、齐读。同一声部的行保持原有顺序。变奏存储另一种休止布局，校验器会核对用词。这个印刷版式针对三场各两个会合点及每段两句的短诗设计。

```sh
python -B rehearsal.py --score my-score.json --read A
python -B print_score.py --score my-score.json --out /tmp/my-edition
python -B verify.py --score my-score.json --edition /tmp/my-edition
```

[实际走谱记录](evidence/walkthrough.txt)由程序重新读取两张导出的分谱并逐拍对齐形成。两版各有 124 拍、六个会合点，四拍预备及场间可选停顿另计。[回归检查](evidence/v3-tests.txt)覆盖错序、缺发令词、共读文字不一致、改拍后重新补休及变奏语义。[印刷图](evidence/print)逐页从发布 PDF 渲染。已有机器走谱与屏幕核验，尚无两名真人对读或纸张实打记录。

## 参照与制作

- 美国诗人学会以页上的编织方式解释对位诗的多重读路。本作纵读店的声部是最后一晚的物品清点，纵读客的声部是一次带回身高线的差事，两轨相遇时旧木头上还出现了另一种水位。[Contrapuntal](https://poets.org/glossary/contrapuntal)
- Paul Fleischman 的双声部诗让声音既能轮读也能同时出现。本作把不同句重叠、单声发令、同句齐读排成可辨的三个动作。郊区街边的面馆情节、台词与插图均为本作新作。[ALA 书目](https://www.ala.org/winner/joyful-noise-poems-two-voices) · [新西兰国家图书馆书目](https://natlib.govt.nz/records/30183215)
- Getty 收录的 Cage 总谱资料将乐器分谱、演奏实现、实时或动画回放分别呈现。这里把共同计时表具体落实为每个角色都能独立使用的一张纸，发令与呼吸可以用耳朵寻回。[The Scores Project](https://www.getty.edu/publications/scores/02/)

四个版式方向分别是窄长的面馆收据（顺读好，难看重叠）、对门折页（能揭开第三种读法，演出要腾手）、俯视式面馆平面（角色位置鲜明，无法可靠标起拍）、拓印本（木框、纸、卷轴三幅版画，横排起拍与发令带）。采用拓印本，保留黑白可辨的字号、文字标签与线宽。A4 宋体台词独立于黑体谱务，朱色仅强化发令区。使用 2026-12-02 查阅的 Codex Designer 自主创作版及其 design-methodology、wish-toolkit 指引完成方向比较和实际 PDF 观察。[Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)

原作、计时器和绘图程序由批次 P11 作者 /root/p11 制作。Noto CJK 字形在 PDF 中内嵌，相关字体许可随附于 [FONT-LICENSE.txt](FONT-LICENSE.txt)。阶段记录见 [iterations.md](iterations.md)。
