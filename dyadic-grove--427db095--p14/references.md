# 方法参照与来源

实际查阅日期 2026-12-02 UTC。三种参照均读到所用段落，未运行原作者软件。

| 参照与层次 | 原有能力 | 在本作品中的检验与差距 |
|---|---|---|
| Berlekamp、Conway、Guy，Winning Ways 卷一，“Berlekamp’s Rule for Hackenbush Strings”，CMU 教学用原书节选第 79–80 页；登记的出版社产品页此次未能打开 | 直接读给定数字的换色点、反解串与负值换色。原书用 3 又 5/8 列例 | 依原理独立实现双向算术并以截茎递归检验。书页没有本项目的可执行拼盘、存档和证书。[原书章节](https://www.cs.cmu.edu/afs/cs/academic/class/15859-s05/www/lecture-notes/WinningWays3.pdf#page=25) |
| MIT SP.268，《Surreal Numbers and Games》，第 1–3、8–9 页 | 给出按颜色剪边的规则、正负零胜类及分量相加/交换颜色取负；以两个半步合成一步说明可加性 | 程序令分量只共享地面，另用双方先手的朴素引擎查验和局。讲义展示了算例，没有提供逐刀存档。[MIT 讲义](https://web.mit.edu/sp.268/www/2010/surreal.pdf) |
| Padraic Bartlett，A Short Guide to Hackenbush，第 1–6 页，尤其 Simplicity Rule 和图 5 | 左右选项构成严格开区间，最简数给出局值；不同棋盘可直接拼合 | 实现双边界、缺一侧、负区间和整数选取，扩展到有共同支撑的小图。讲义不负责一般输入的复杂度上限和错误通报。[芝加哥大学讲稿](https://www.math.uchicago.edu/~may/VIGRE/VIGRE2006/PAPERS/Bartlett.pdf) |

游戏规则与数学方法依上述资料重新实现。代码、样局、文本和游戏输出为本次原创；未复制第三方书页、插图、代码或数据。标准库随 Python 发行。截图使用本机 DejaVu Sans Mono 及 Playwright 附带的 xterm.js，仅分发实机输出，不附字体或工具。本项目未单独授予额外的第三方材料许可。
