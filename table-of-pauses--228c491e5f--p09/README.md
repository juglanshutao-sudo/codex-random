# 空椅

**末班渡口的三次交接。** 明早值班室拆除。小岑来还一只借了几十年的杯，辛桐带来一张没有撕口的票。禾生领了三段捆绳，屋里却有四把椅子。三人围桌，在第四把椅子上给陆秀禾留一班船的时间。

## 拿走这部戏

三人各选一个角色，只打开该角色的 PDF。每份两页，第一页摆台，第二页是只给本人的私谱。A4 原尺寸，双面沿长边翻页或单面打印均可。桌上放一只空杯、一张废纸和两枚各不相同的小记号。摆台图标明大家的位置。表演全程可坐着，也可无声进行。

| 坐在哪里 | 领什么 | 带到桌边 |
| --- | --- | --- |
| 西，小岑 | [借杯人](print/cup.pdf) | 空杯、一枚瓶盖 |
| 东，辛桐 | [折票人](print/paper.pdf) | 废纸、一枚纽扣 |
| 南，禾生 | [收凳人](print/chair.pdf) | 面前留出捏住桌沿的地方 |
| 北，陆秀禾的位子 | 空置 | 一把椅子 |

第三次松手后，愿意的人填一张[当班纪要](print/after.pdf)。纪要允许各人记下不同的顺序。准备演出时请把包含实际台词的[公开样演](evidence/sample-rehearsal.txt)留到散场后看。

## 一场可以如何变化

报数、注销、留座三幕都由收凳人的手势放行。杯和票可以交换先后，也可以一同起手。两人各在起手的一刻看对方记号所在的位置，决定本次说出哪一句。一个先做、一个等候时，后来者可以接住前人的动作；两人同时起手时，两句都可能落在尚无人回答的房间里。每幕的结束需要所有三个人捏住桌沿，而后同松。杯与纸留在动作完成的位置，可见的记号代替听觉判断。任一人均可中止。

每句可以默读，每一个搬杯、折票的动作可以跳过。两枚记号与合幕手势让其他人知道还在演。结束后留下的是一次参与者安排的迟疑、接话和空位。角色的私人记忆与未被选中的一句可以一直留在纸上。

## 本地读谱和样演

Python 3.10 或更新版本可从本目录运行。离线读谱及排演仅用标准库。

```sh
python3 rehearse.py --role cup
python3 rehearse.py --order CPT
python3 rehearse.py --order PTC --quiet --pass-actions
python3 rehearse.py --order TTT --json
```

单角色读谱接受 cup、paper、chair。三字符各管一幕，C 是杯先，P 是票先，T 是同时起手。模拟时三个本地子进程各收到一份私谱。协调器把当前幕、阶段、桌心的记号、捏着桌沿的人广播给它们，再调度各自提出的合法动作。可读的回放含演员本场采用的动作和说出的台词，私下记忆留在进程内。模拟中的同起手按同一份桌面快照读句，文本按排版先后显示。设定顺序不等于测量真人反应时长。

用以下命令复查两种事件先后、27 种三幕组合、全程默读和跳过物件、PDF 页数及台词隔离。检查还会从最终 PDF 渲染一份[印张合样](evidence/print-proofs.jpg)。

```sh
python3 tools/probe.py
python3 -B tools/check.py
python3 tools/print_scores.py
```

检查需要 PyMuPDF、Pillow，重新排版另需 fontTools、fontconfig 和 Noto Sans/Serif CJK SC。PDF 已嵌入字体。打印及演出无需这些软件。

## 三个参照

| 作品与所读材料 | 对本作的具体影响 | 可核对处与距离 |
| --- | --- | --- |
| George Brecht，《Drip Music》。Getty 文章比较高处倾倒、地面滴水等演法。 | 固定可观察的物件关系，让演员决定完成动作的时间和重量。 | 票可以立稳，也可以倒下；两种结果都能送记号。《空椅》的分支台词比简短事件谱更规定人物。 [Getty](https://www.getty.edu/publications/scores/06/commentary/) |
| Alison Knowles，《Make a Salad》。Getty 的首演照片记录与 Smithsonian 口述史条目。 | 共同做完一件日常小事，自身就能构成终场。 | 三人捏桌沿才收幕。模拟能检查三次会齐；桌沿手感与相互等待要由真人同桌体会。 [Getty](https://www.getty.edu/publications/scores/object-index/476/) · [Smithsonian](https://www.aaa.si.edu/collections/interviews/oral-history-interview-alison-knowles-15822) |
| Yoko Ono，《Cut Piece》。MoMA 作品页记录参与者上前的长短停顿与表演者可选择结束。 | 把迟疑和拒绝写进结构。 | 每个对象动作可用记号略过，每句可默读；交叉双手可停演。这里的参与限于三人各自控制自己的物件。 [MoMA](https://www.moma.org/momaorg/shared/flattened_pages/moma_learning/yoko-ono-cut-piece-1964/) |

以上参照依据馆藏资料和关于演出的文字记录。剧情、台词、分角、摆台图和演员谱为本项目创作。作者为批次 P09 负责人。阶段变更见[排演记录](evidence/stages.md)。

## 验收与实演边界

三份角色谱各含完整摆台图和共同规则。每份保留本人的三幕记忆、动作和台词；杯与纸各有两套分支句。另附可打印的演后单、可逐行跟演的有声及默读样演。本地已运行三进程分角排演；本次没有三名真人同桌，也未实际出纸。手势视线、阅读距离、拿纸时用手是否顺畅、停顿是否有戏，仍需现场判断。读谱程序与数字样演没有计时、语音识别或动作感知。
