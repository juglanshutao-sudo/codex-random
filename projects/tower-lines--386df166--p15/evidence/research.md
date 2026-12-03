# 需求与对照

- 实际使用观察：Association of Ringing Teachers 的 Plain Bob Minor 教师手册第 3 页让教师用图指出各 place bell 的入点，再让学员轮流在 inside bell 上跑 plain course。项目据此允许选钟、在每段标交接行、打印全程。这是有文献记录的教学活动，尚未进行现场教学试用。[教师手册](https://ringingteachers.org/application/files/3816/2558/3383/Plain_Bob_Minor_Workshop_-_Teacher_Notes.pdf)
- **方法登记与规范。** CCCBR Methods Library 明述输入新方法后私下分享、检查名称及位记法冲突的编创流程。Framework 附录 A 的规则 5–7 给出隐含边位、右侧镜像的 Grandsire Doubles 和双侧镜像。用它约束语法与错误输入。[方法库](https://cccbr.github.io/method-collections/) · [位记法标准](https://framework.cccbr.org.uk/edition2/placenotation.html)
- **Blueline。** Plain Bob Minor 条目给出 x16x16x16,12、首 lead head 135264、每 lead 12 变和每 course 60 变。我们从独立换位映射重新生成全部行，未复制其图片或程序。[Plain Bob Minor](https://rsw.me.uk/blueline/methods/view/Plain_Bob_Minor)
- **Change Ringing Toolkit / RingBell。** Plain Bob Minor 的教学页可切换选钟与图式，并用练习工具让使用者报自己的位次。这引出本工具的可打印连续钟路、逐变位次及完整行号。网页还讲解 bob 与 single，本版初始目标为 plain course。[教学谱例](https://ringbell.co.uk/methods/pb6.htm)

## V0

假设：在 6 钟上，逐次反射半 lead 再追加 12，能达到公开首 lead head 并在第 60 变首次按整 lead 回 rounds。运行 `python evidence/v0.py`，独立固定下标表核对六个 lead heads 及 60 个无重复行。[原始输出](v0.txt)

## V1

标准库 CLI 解析普通位记法、自动推断外位，生成可选长度或整个 plain course，对首个重复给出行号，可打印跟踪谱和结构化记录。运行 README 三例、六项测试和示范页生成。冻结文件清单位于 v1.sha256。

## V2 · 十二钟谱面校正

独立评审通过 Chromium 测得合法十二钟的长 PN 越过右边界 15.12 个单位，实际会截字。[原始审查](../reviews/p16.md) 现按最长位记法预留列宽，PN 右对齐，最后一钟与最长 PN 之间仍有阅读间距。十二个符号的回归先失败后通过，保证可同时看清钟路和位记法。[改前](v2-before.txt) · [改后](v2-after.txt)

## V3 · 可练习的带调用段

RingBell 教学页把普通、bob、single 同场比较，ART 教师手册要求指出每个 place bell 的起点。V2 仅能打印重复的 plain lead；V3 接受任意段末的单变替换，文本、证书和纸谱采用实际 PN，并在谱上给出起止位次。练习 Turn at the Quay 由两个 plain–bob–single 短语组成，每一段末端仍可用普通纸笔检查。独立展开得到 72 变、72 个不同的非终点行，复归 rounds。运行示例及六个段首见 examples/workshop.md。

V3 打印检查：Chromium 真正导出两个 A4 横向 PDF，每份两页，纸张 841.92 × 594.96 pt。十二钟最长 PN 1234567890ET 的文字边界为 [215.66, 295.00]，完整落在 300 单位宽的面板内。已将回港练习首页从 PDF 光栅化目读，横向三栏的 0–12、12–24、24–36 行衔接正常，3 号钟蓝线与段末 PN 12、14、1234 均可辨。
