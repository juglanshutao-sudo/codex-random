# 独立复现终审

评审人 /root/repro。被审提交 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。逐文件从该提交的 Git blob 提取到独立临时目录，执行下列项目入口。

**首审项已关闭。** `python -B reviews/reproduction_check.py` 的三尺度、六点序、54 次有理圆心对照吻合。另执行 `python -B incircle.py scan --offset 9007199254740992 --count 24 --seed 7 --reps 1` 并读取新增 template 字段。ring 的理想 on 分别迁至 inside 10、on 1、outside 11、degenerate 2，标注改变 23；line 的 degenerate→inside 为 24，标注改变 24。实际分类保留，模板改变有独立可读计数。

**局部翻边通过。** 执行 `python -B incircle.py edge-walk samples/ring-edge.json --axis x --steps 193`，387 个点逐行用 Fraction 读取 query_hex，以 x²+y²−25 的精确符号断定 keep/tie/flip。193/1/193，过滤全对，普通法 4 次行动有误，300 项至少一次回退。再次用平移后四点 [[15,9],[13,13],[10,14],[5,9]]，x 和 y 轴各 23 步，以 (x−10)²+(y−9)²−25 复核全部 94 项。x 轴保留/共圆/翻边为 23/1/23，y 轴为 46/1/0。另把凹四边形 [[0,0],[2,0],[1,.5],[0,2]] 用 x 轴各 2 步检测，5 行均为 ineligible。10 项单元测试通过。结论适用于所给边界次序和单条当前对角线的本地判定；没有从单次认证推断单调阈值。未发现阻塞项。
