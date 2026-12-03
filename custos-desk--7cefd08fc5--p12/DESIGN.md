# 教案与界面取舍

## 开工预期（2026-12-02，V0 实现前）

教师在课堂更改行宽或转移谱号时，需要留住各音节的音高，又能指着前一行结尾找下一行起音。两个困难是出行谱号和入行谱号可各不相同，以及一整音节含多个音群的宽度必须同时容纳歌词。候选历史中 Pleat Score 处理手风琴指法，Bell Orbit 生成对位，这里的核心是校对音节和版面。

在 C 谱号位于第二线的练习中，底线为 A3，E4 在第 4 个半格（底线为 0）；换为第三线 F 后，底线为 B3，E4 在半格 3。若下一行从 E4 开始，上一行预告应为 4。任一错误、把导音加入试听或改变音序即否决原型。V1 再按三种宽度独立复核手算音名、半格和 MIDI，过宽音节必须显示位置并阻止不完整输出。这里采用 C4/F4 作固定练唱参照。

## 已读材料与实际工作流

以下材料均于 2026-12-02 阅读。只采用规则和需求线索。所有练习文字、选音、图形与程序均为本项目创作。

- Gregorio 的手动换行可强制或抑制自动导音；跨行设置也影响自动换行。落实先区分人为换行与宽度换行，初版对两者均加导音。差距是缺少逐行抑制和段落宏。[Custos Control](https://gregorio-project.github.io/tips/custoscontrol.html)
- GABC 的高级说明区分音群、音节、字间距，允许不可断区，默认行末提示下一行的首音。落实一个音节含若干音群且整组排版。初版换谱号时换行，不能在行内换号，也没有三音以上连写、延音或装饰。[Advanced GABC，Spaces / Ends of line / Custos](https://gregorio-project.github.io/gabc/details.html)
- Illuminare 的实际操作页给排版者选择纸宽、间距，并提供 GABC、Gregorio PDF、EPS。项目把读谱教师需要的宽度、播放和矢量样张放在同一页，V1 可用 SVG 和本项目 JSON。GABC 交换列为下一阶段的实质差距。[Source & Summit 旧版编辑器](https://www.sourceandsummit.com/editor/legacy/)
- 教本图例从底至顶数线，F 标在 fa，do 在下三格；传统演唱可取合适移调。本项目固定 A4=440 Hz 等律，只作为教学回听。[Basic Gregorian Chant and Sight Reading，第 13–15 页](https://media.churchmusicassociation.org/books/basicgregorianchant_1960.pdf#page=15)
- GregoBase 维护者说明转录与 SVG 分发工作流，印证可编辑源档与分享版各有用途。此项目处理原创单旋律课堂短谱，未复刻该库内容。[GregoBase](https://gregobase.selapa.net/)

## 界面比较（实施前）

1. 纸墨校样台。左边打开谱页，右边为选中音节校注栏。暖白、黑色方符、赭红线、青墨选中，留白使横向音群易辨。点歌词即编辑；小屏谱在前。
2. 排练指挥屏。深底大号逐字字幕配下一音提示，触控前后推进。适合合唱排练，但同时检查两个谱行以及左右音节不便。
3. 横向活字盘。音节作可拖动铅字，在底部抽屉换字模。能表现工序；长句滚动和键盘操作负担过大。
4. 双栏档案校勘表。左为逐项音名表，右为紧凑墨印，纯黑灰细网格。方便抄录查错，手机先看到表而难察觉导音。

选第一案。首页先呈现原谱、宽度、试听和现选音节。纸上带框的淡青色定位当前音节，演奏时整音节显色，单个正在响的符头高亮。键盘可在音节间移动。代码与外部照片/字体无依赖，手工绘制 SVG 是乐谱内容。参考了指定版本的 SKILL.md、design-methodology.md 和 craft-patterns.md 的四方案收敛、在稳定状态检查截图与窄屏控件规则。[Codex Designer 8485e3b](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)
