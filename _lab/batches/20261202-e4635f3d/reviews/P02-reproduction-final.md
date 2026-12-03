# P02 复现终验

独立复现评审 /root/replicate，终验提交 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`。以该提交的 Git 树逐文件核对 blob ID，将匹配的文件复制到独占临时快照，所有命令均在项目目录执行，产物另存。

**通过。** 在 CPython 3.12.14、系统 C99 编译器、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8 下，重跑原先被错误接纳的短链，以及新增的 24 条长链。以下各次 analyze 使用对应新模拟的输出。

```sh
python experiment.py run --out bad --sizes 4 --temperatures tc 4.5 --seeds 2 --warm 8 --blocks 1024 --seed 3
python analyze.py bad --out bad-report
python experiment.py run --out shortest --sizes 8 --temperatures tc --seeds 4 --warm 128 --blocks 512 --seed 910
python analyze.py shortest --out shortest-report
python experiment.py run --out long --sizes 24 --temperatures tc --seeds 12 --warm 8192 --blocks 32768 --seed 746419
python analyze.py long --out long-report
python budget.py --results long-report --size 24 --temperature tc --budget 1000000
```

1. seed 3 在 Tc、4.5 的 Wolff |m| 偏离枚举值 +11.95873、−10.15834 个标准误，CSV 标记两项失败，命令退出 2 并明确报出 2 项。另以初审从头生成的默认 128 链重新分析，正常退出，L=4 最大绝对 z 为 3.64933。
2. 512 块运行退出 0，ratios.csv 六行的点估计及区间全部有限，每项至少八个批次。原先触发自由度不足的半链/256 未被列为可估组合。
3. 新长链 24 个 blocks 数组、5,505,024 个整数量与冻结证据逐一相等。独立从转移一二阶矩计算边际方差，将每链分批，以批均值样本方差、平均邻边访问数及跨链几何均值换算效率比。L=24、Tc、|m| 的批宽 512、1024、2048 分别给出 55.03870、64.63351、60.45460。主批宽有 32 批，正式表的逐格 95% 区间为 52.23077–79.98140。预算入口每百万邻边访问给出 2.59 个局域 ESS、167.09 个 Wolff ESS。

验收支持所测有限晶格临界点的效率排序；长、短链及分批宽度确实改变点估计，固定宽度区间仅对应该项估计。初审指出的两处复现问题均已处理。
