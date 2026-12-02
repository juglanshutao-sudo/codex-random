# 第一轮独立复现与反例

被审提交 `23b7e9f85041032813f03c844af9cb49e4de0f45`。独立评审人 /root/repro。只读 git diff 核对该项目无工作树差异，按 git ls-tree 文件清单逐文件核对 blob 哈希，复制到临时目录运行。以下命令从项目根目录执行。独立检验见 [reproduction_check.py](reproduction_check.py)，以 `python -B reviews/reproduction_check.py` 运行。

查阅 protocol.md、references.md 的同步公告板约定、queue_model.py 与 lab.py 的事件与时间换算。分别执行 `python -B lab.py replay examples/herd.csv --out hand`、`python -B lab.py study --out replay`，用 diff -qr 对 evidence/replay、evidence/study 比较，两个目录均逐字节相同。四单示例新鲜与冻结策略均等 3，冻结策略错选率 25%。默认 n=12、B=1、T=8 等待差相对即时为 1.652。7 项单测均通过。

独立脚本另构造三台七单的整数时间轨迹，逐刻扣减队首剩余服务，先完成、再广播、再逐个读入并列到达，与 CLI 每行的两份真实队长、去向和等待核对。T=3 时随机路由 0010012、即时路由 0210120、冻结路由 0012120，全部吻合，覆盖三单与刷新、完工同刻。

待修的时间契约：合法到达 100000000000.000001 与 100000000000.000002 在导出的逐单 CSV 均显示 100000000000.0，导致两个不同微刻成为同时到达。此外输入 1.00000000000000000000000000001 按约定应拒绝，CLI 实际成功（返回 0）。前者由 /SCALE 的浮点转换引起，后者由 Decimal 在默认上下文精度下乘法预先舍入引起。验收需区分合法时间的相邻微刻，能从 CSV 精确读回，并对含非零亚微刻尾数的输入返回 2 和行号。常规登记窗口的研究结论可复现。
