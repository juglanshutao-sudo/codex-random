# 阶段记录

## V0 · 规则风险探针

目标是查明已吃棋子提前移除能否改变最大值，并验证途中到达对方底线的行为。先单独完成二维坐标慢程序，遍历每个目标格、检查线段阻挡，再对比保留/提前移除两种设置。运行 `python3 -B oracle.py`。白王 28，两敌兵 22、33，保留时有六条一吃，提前移除时得到十八条二吃；13×2×11 是白兵两吃后离开底线的线路；32 的两条局部完整路线吃数分别为 1、2。当时仍缺正式射线引擎、裁定、存档及端到端接口。[逐条原始路线](evidence/v0.txt)

## V1 · 可调用裁判与存档

实现了深格射线枚举、全盘最大筛选、平走、升王、节点预算、拒绝见证、帧级盘面及多手存档重演。独立二维程序继续用作对照。以下命令在项目目录执行。后缀 `--save` 要求新路径，复现可选临时目录。

```sh
python3 -B verify.py
python3 -B bench.py judge samples/short.json 32 21
python3 -B bench.py judge samples/short.json 32 23 12 --save example-record.json
python3 -B bench.py replay example-record.json
python3 -B bench.py replay samples/jansen-wesselink.json --ply 16
python3 -B bench.py list samples/short.json --limit 3 --json
```

实际结果包括 3,288 个局面对照通过、17,493 条接纳路线逐条核算物料差，以及重放公开实战 18 个半回合。拒绝与预算上限命令分别退出 1、3，其他示例返回 0。覆盖持久化拒绝后不留文件，已有存档不被覆盖，载入后续走一步，篡改晚于展示点的一手仍定位报错。剩余事项为独立评审发现、复杂局面资源上限和赛事级历史规则边界。[完整检查](evidence/v1-checks.txt) · [拒绝](evidence/refusal.txt) · [接纳](evidence/accepted.txt) · [存档](evidence/turn.json) · [重放](evidence/replayed.txt) · [实战](evidence/game-ply16.txt) · [预算](evidence/budget.json)

## V2 · 修正合法平走后的首错段号

独立评审在冻结版本 ce006774 上报告两条标准开局反例。复现 `31 26 21` 与 `32 28 23` 时均得到 `step=1`；单走前两格都合法。原代码遇到多落点输入就从第一段开始按跳吃解释。修正为先检查第一段是否平走、全盘是否有吃子义务，再定位多余段。两例现在均返回 `after_quiet_move`、`step=2`、退出 1，见证分别为 31–26 与 32–28。[独立发现](reviews/system-v1.md) · [相同四个输入的修改前输出](evidence/v2-before.txt) · [修改后输出](evidence/v2-after.txt)

对每个被拒路径，逐格过滤全盘可接纳路线，为每个前缀输出仍能完成的数量、一条完整见证和下一落点。总见证优先选与候选保持相同前缀最久的合法路线。局部走得通的短吃前缀可能有零个全盘合法续着。无法走的首跃、连吃中断、合法终点后多跳、强制吃子及错误起子均另设覆盖。运行 `python3 -B check_diagnostics.py` 验证十例及各个前缀的见证可接纳，再运行 `python3 -B verify.py`，原有 17,493 条路线对照继续通过。当前诊断针对已给的完整落点串，公开谱中的简记交给 V3。[十例结果](evidence/v2-checks.txt) · [完整回归](evidence/v2-regression.txt)

## V3 · 从公开棋谱的起止格还原逐跃存档

V1 接受完整路径时，读者必须先自己补上原谱省略的中间落点。参照 Branch Goban 的“从外部棋谱读取、诊断并重新打开”，加入 `score` 子命令。在每一手的当前棋面上，同时核对记号种类、起止格及全盘最大吃子；唯一时还原所有被吃格，歧义时列出全部匹配路线供录谱者核对并补上落点。可从现有存档续录，保留既有手数。仅全段通过后才保存。支持数字单线谱；带标签、注释与嵌套变化的 PDN 文件仍须先取出所需主线。

```sh
python3 -B bench.py score samples/initial.json samples/jansen-wesselink.score
python3 -B bench.py score samples/initial.json samples/chizhov-dan-gur.score
python3 -B bench.py score samples/ambiguous.json samples/ambiguous.score
python3 -B check_score.py
```

实际还原 H. Jansen 对 W. Wesselink 前 18 手，生成的存档和 V1 独立转录的 JSON 对象一致。新增 A. Chizhov 对 I. Dan-Gur（1983）前 20 手，白方 37×17 唯一还原为 37×28×17；吃 32、22。合成飞王回环的 28×28 对应两条不同次序的四吃，退出 1、列出两条、无输出存档。两条路线单独补全后均能接纳。额外实测续录、回合标签、记号错误位置、低预算及防覆盖。[公开谱输出](evidence/score-public.txt) · [1983 年实战](evidence/score-1983.txt) · [歧义](evidence/score-ambiguity.txt) · [接纳存档](evidence/score-record.json) · [V3 自验](evidence/v3-checks.txt)
