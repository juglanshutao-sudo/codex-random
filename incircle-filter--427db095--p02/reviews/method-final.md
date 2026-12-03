# V3 方法与实现独立终审

评审人 /root/method。被审提交 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。核对工作树与提交的项目差异为空，并在临时目录按提交清单逐文件复算 Git blob SHA-1 后运行。首轮触发条件见同目录 method.md。命令均从项目根目录执行。

**通过。** 重放 `python -B incircle.py scan --steps 0 --offset 0 --count 6 --reps 1` 得 same_world_bits=6、nonzero_local_steps_lost=0。再跑 `python -B incircle.py scan --count 40 --reps 3 --scale 7 --steps 2 --offset 137438953472 --seed 3819`，这两项均为 40。README 已解释兼容字段的逐位相等含义，首轮“零步也报告丢失”已关闭。

运行 `python -B verify_edge.py` 并以 cmp 核对 evidence/v3-edge-verification.json，内容一致。V3 的 edge-walk 在 x 轴 ±32 步的 65 点中全部回退，普通法有 4 条换边判语与判官不同；±256 步的 513 点中回退 300 条。y 轴 ±4 步的 9 点中有 8 个严格圆外，普通法在这 8 个点给出错误操作。判定翻边的交叉条件要求两条对角线严格在内部相交；对凹四边形、共线、重复和交错次序，复验输出均为 ineligible。

独立把 samples/ring-edge.json 中每个 (x,y) 换成 (128−16y,−16+16x)，通过 `python -B incircle.py edge-walk rotated.json --axis y --steps 48` 测新圆。解析核对以实际输出的 query_hex 转成 Fraction，再比较 (x−128)²+(y+16)² 与 80²。97 行按几何真值得 keep 48、tie 1、flip 48，过滤器的对应动作全部吻合，普通法错 4 行。全部 10 项单测通过。实验支撑所给局部凸四点与输入精度范围内的结果。
