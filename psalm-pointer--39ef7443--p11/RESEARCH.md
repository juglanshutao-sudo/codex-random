# 需求与参照

**实际观察。** 圣本笃会的汇总表给出 Tone 2 中止一重音、终止一重音且前置一准备音；其他调有两重音和不同的例外。领唱者面对的不仅是固定的音符序列，还要数准准备音和文字重音。[Order of Saint Benedict · Psalm Tones](https://archive.osb.org/gen/topics/psalmtones.html)

**实际观察。** Gregorio 把每个音节后的连续谱字放在同一对括号内，词间用空格，独立小节线有自己的括号。因此即使歌词肉眼相同，在词中插入一个空格仍是改变乐谱。在本项目中，以独立 Gregorio 6 编译器解析输出，对照字、音簇、词内位置与两个换气记号。[Gregorio · GABC notation](https://gregorio-project.github.io/gabc/)

**实际观察。** Bloomfield 的 Psalm Tone Tool 提供中止和终止规则、可重复起音、不同的准备音与重音格式，并可下载 GABC。这确立了可编辑诗篇调和可印谱的既有使用场景。[Benjamin Bloomfield · Psalm Tone Tool](https://bbloomf.github.io/jgabc/psalmtone.html)

**推断与设计取舍。** 给原创短诗配调时，两处词重音都合规则的情况值得领唱者亲选。这个工具把词与调式分开保存，能比较两个终止式或在某个音节锁定角色并附理由。样本由作者编写，没有访问堂区、真实排练参与者或安排礼仪审订。两个调式是原创教学习作，River 只取 Tone 2 的重音／准备音数量作为手算基线，音高、三种尾型与 Arches 终止式均为本作设定。
