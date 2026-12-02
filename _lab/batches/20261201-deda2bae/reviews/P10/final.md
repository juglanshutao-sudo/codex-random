# P10 V3 最终独立验收

实际 task ID `/root/science_repro`，未参与实现。冻结 commit `56b6dd6cc448195286986fd59b13ce77dfb8607c`，项目 tree `c366b2e7b7da6fbaeec99d65cb58b43e2225e399`。2026-12-01 UTC，Linux x86_64、Python 3.12.14。

## 新截图盲审记录

先看冻结 evidence/lesson.png 与 lesson-narrow.png，再读本次设计与命令。两张实际终端图都完整列出第 1 轮第 4 手、玩家 Ada、落字前 CLA、实际 +N 与替代 +S。两个候选纵向排列，每项都有 Ada 和 House 行。颜色之外还用 PLAYED / ALTERNATIVE 标签区分，胜负解释紧跟对应方。窄图中前提句折成两行，两个词组和各自路线仍在同屏，底部 table 与输入光标可见。仅以截图看，Sample: K -> CLANK 中 K 的出招者需靠读者结合题头推断；不妨碍区分两本词表导致的结果。

## 窄终端实玩与重开

在冻结目录启动真实 PTY，执行 `stty cols 37 rows 32`、`NO_COLOR=1 python -B parlor.py --seed 426 --save /tmp/independent-deda/p10v3/match.json`。逐次键入 compare、c、a、compare、compare 1 4、compare 1 5、table、quit。活局 compare 显示“Live decisions stay hidden”。CLAN 使 Ada 输分。封盘后的默认和指定第 4 手均显示 N 和 S 两种选择，较长的英文句子在窄行折行，命令和输入提示完整可见；指定第 5 手结算事件被拒绝，提示选落字事件。table 返回比分 1/0。

另开 41×33 PTY 运行 `NO_COLOR=1 python -B parlor.py --load /tmp/independent-deda/p10v3/match.json`，键入 compare 1 4、table、next、challenge、quit。对比给出相同两条路径。下一轮 Ada 先行 H，接受质疑后以 HALO 举证，比分变为 1/1。首份 JSON 仅含 c、a，比较和错误选择没有进入动作历史。

## 路线与边界

独立读取 lexicon.txt 的四字母以上词，用 SHA-256 对 card/426/word 的前八个十六进制位取模重建 Ada 的 42% 判据，不调用产品的求解器。得到如下真值。

|落字后的词头|Ada 笔记本|House 馆藏|
|---|---|---|
|CLAN|自身未录，延长仅 CLANK|CLAN 本身成词，另有 CLANG、CLANK|
|CLAS|自身未录，无延长词|可续 CLASH、CLASP、CLASS，下一手全会成词|

compare 显示在 Ada 的笔记本里 +N 能逼对方接 K；馆藏判 +N 当场成词失分。+S 在馆藏有逼对方接 H/P/S 的胜路，而 Ada 没有这一分支。实际交互和独立枚举一致。`python -B test_parlor.py` 12 项通过。`python -B verify_lesson.py` 对 House 的 4701 个走法和 Ada 的 2293 个走法校验胜负与示例路径奇偶，均通过。

**判断**　支持 V3 成品验收。V1 中“回放还需手工切到 study 才能解释同一步替代选择”的差距已在封盘比较中得到处理。举证与虚张声势仍由玩家决定。compare 给出的是指定词表、诚实续字假设下的一条示范路线。
