# P11 回文轨道独立终审

评审员 /root/resume_play_final，未参与实现。冻结提交 `741ccece7d9bfb327c0e362e237b3c135cd1d47e`。用 git archive 提取该项目，在 Linux、Python 3.12、Inkscape 1.4 和 Poppler 环境检验。

先看 V3 印样。沿三角上方的“潮”向右顺读“潮磨岸”，向左“潮泊月”；右上能直接读到分列的种子和版标，右下有“7 句 / 14 字”。实际运行 `python3 orbit.py --seed 14 --length 6 --anchor 月 --require 灯 --out other.svg`。第二版同一整数种子、同一题名，印出不同版标 64043D6AF4，默认版为 866CC299C5。Inkscape 转出 A4 单页 595.276 × 841.89 pt，Poppler 栅格化后亲看，换成月字开头，双向起句“月载舟”“月泊潮”，页脚 6 句 / 12 字；标题、环和两列读本都在纸面内。原先按 seed 重号的问题已解决。

把 `--vocab` 指向不存在的文件，独立执行 `python3 orbit.py --reprint evidence/v1/borrowed-shore.svg --out fromold.svg` 并从复印件再印，两张都与仓内 V3 原作逐字节相同，SHA-256 为 0eb4c0d98dd99b4e2207541f96f8d1777dfd1e7dbdafc0200c09f8b7c4fc1717。自制月版复印也逐字节相同。另将内嵌顺读第一句改为“特意改”，保留词表、种子和其他字不动。程序拒绝不一致的版样（退出码 2），预先存在的目标字节完整。项目 `python3 -B verify.py` 通过。

循环阅读和纸面身份都可复验。专用补字字体仍需另给；本轮查看了屏幕和数字打样，没有实体打印机。独立终审通过。
