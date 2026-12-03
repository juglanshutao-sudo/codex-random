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
