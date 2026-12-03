# 需求与对照

- 实际使用观察：Association of Ringing Teachers 的 Plain Bob Minor 教师手册第 3 页让教师用图指出各 place bell 的入点，再让学员轮流在 inside bell 上跑 plain course。项目据此允许选钟、在每段标交接行、打印全程。这是有文献记录的教学活动，尚未进行现场教学试用。[教师手册](https://ringingteachers.org/application/files/3816/2558/3383/Plain_Bob_Minor_Workshop_-_Teacher_Notes.pdf)
- **方法登记与规范。** CCCBR Methods Library 明述输入新方法后私下分享、检查名称及位记法冲突的编创流程。Framework 附录 A 的规则 5–7 给出隐含边位、右侧镜像的 Grandsire Doubles 和双侧镜像。用它约束语法与错误输入。[方法库](https://cccbr.github.io/method-collections/) · [位记法标准](https://framework.cccbr.org.uk/edition2/placenotation.html)
- **Blueline。** Plain Bob Minor 条目给出 x16x16x16,12、首 lead head 135264、每 lead 12 变和每 course 60 变。我们从独立换位映射重新生成全部行，未复制其图片或程序。[Plain Bob Minor](https://rsw.me.uk/blueline/methods/view/Plain_Bob_Minor)
- **Change Ringing Toolkit / RingBell。** Plain Bob Minor 的教学页可切换选钟与图式，并用练习工具让使用者报自己的位次。这引出本工具的可打印连续钟路、逐变位次及完整行号。网页还讲解 bob 与 single，本版初始目标为 plain course。[教学谱例](https://ringbell.co.uk/methods/pb6.htm)

## V0

假设：在 6 钟上，逐次反射半 lead 再追加 12，能达到公开首 lead head 并在第 60 变首次按整 lead 回 rounds。运行 `python evidence/v0.py`，独立固定下标表核对六个 lead heads 及 60 个无重复行。[原始输出](v0.txt)

## V1

标准库 CLI 解析普通位记法、自动推断外位，生成可选长度或整个 plain course，对首个重复给出行号，可打印跟踪谱和结构化记录。运行 README 三例、六项测试和示范页生成。冻结文件清单位于 v1.sha256。
