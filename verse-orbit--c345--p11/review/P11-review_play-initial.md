# P11 回文轨道，初审
评审任务 /root/review_play，独立视觉及体验席，未参与实现。提交 7ecfdf9bbaf0e41924ab01e6ac0c4c97e6e64151。专用目录 /tmp/p11-review-h0dzz9yo/verse-orbit--c345--p11。原图盲审记录于 visual-first-play.md。Linux，CPython 3.12.14、Inkscape 1.4、Chromium 156.0.8078.79、Poppler。

在读源码前沿海报朱色起点，实际拼出“潮磨岸、岸缝影”和“潮泊月、月载舟”，以共享末首起下一句。python3 orbit.py --out ../canonical.svg 与提交的原版 cmp 一致，SHA-256 b5dd1687f3a157df842f3b34137d306bdfb406839b83b0ebf7150a54f58da105。另以 --seed 213 --anchor 月 --length 6 --require 灯 --out ../moon.svg 重制，顺读“月遮帆，帆隔岸，岸枕舟，舟牵灯，灯浮潮，潮泊月”，逆读“月泊潮，潮浮灯，灯牵舟，舟枕岸，岸隔帆，帆遮月”。Inkscape 转 PDF，pdfinfo 报 1 页 595.276×841.89pt A4，pdftoppm 栅格化后亲看标题、圆环、脚注和双栏均完整。Chromium 对默认 SVG 的 A4 100% 打印 PDF 也是一页（595.92×842.88pt）。没有实物打印机。python3 verify.py 通过。

主要印制缺口，纸质成品的版号不足以识别诗版。默认作品与 --seed 14 --anchor 月 --length 6 --require 灯 两张 SVG 的 SHA 各以 b5dd1687 和 89b15e91 起，两套环顺读分别起“潮磨岸”“月载舟”，标题却都为“借岸”，并且都印 PLATE / 000014。press.py 的版号只取 seed，用同种子换词表、约束也会重复。展出或交换纸本时，原数字不能用于指定版，SVG metadata 无法随纸阅览。建议将种子标为 SEED，给规范化输入或实际诗环再生成可区分的短版标；用同一整数两种环和同一输入两次重印验证。右下“7 / 14”也缺乏纸面单位，可顺带标明句数与环上字数。

与《璇玑图》的空间原件连读性相较，此作清楚允许往返一环；与 Solt《Forsythia》相比，内圈纹理与某句语义的对应仅靠观察难以说出，更多是整体构图。读诗和数字试印目标均达到，建议完善纸本身份标识。
