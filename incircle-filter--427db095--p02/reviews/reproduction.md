# 第一轮独立复现与反例

被审提交 `23b7e9f85041032813f03c844af9cb49e4de0f45`。独立评审人 /root/repro。只读 git diff 核对该项目无工作树差异，按 git ls-tree 文件清单逐文件核对 blob 哈希，复制到临时目录运行。以下命令从项目根目录执行。独立检验见 [reproduction_check.py](reproduction_check.py)，以 `python -B reviews/reproduction_check.py` 运行。

查阅 PROTOCOL.md、REFERENCES.md 的点序及真实输入约定、README、incircle.py 和 predicates.py。运行 `python -B incircle.py scan --count 48 --seed 271828 --steps 1 --failures failures.jsonl`，88 条失败坐标与 evidence/failures.jsonl 逐字节相同。运行 `python -B incircle.py replay samples/manhattan-beach.json`，朝向 -1、圆符号 +1，判为 outside，两阶段均直接认证。`python -B -m unittest -q` 的 8 项均通过。

独立脚本从三点平分线精确求有理圆心，再比较查询点和顶点到圆心的平方距离。54 个用例跨越六种点序、圆上/向内/向外一格、三种尺度 2^-200、1、2^180。逐例经过 CLI 文件入口，过滤判语全部吻合，普通法有 24 个与此真值不合。此覆盖不替代误差界证明。

待改进的分组解释：`python -B incircle.py scan --offset 9007199254740992 --count 24 --seed 7 --reps 1` 接受该输入。ring 行的精确真值是 inside=10、on=1、outside=11、degenerate=2；line 行的 24 例都为 inside。整数模板在平移量化后已改变，名称及默认说明“精确共圆/共线定义点”无法再说明这两行的实点几何；过滤器正确。验收应能从行级输出或紧邻说明识别这种模板失真，复验该输入及默认组，保留实际判官读数。
