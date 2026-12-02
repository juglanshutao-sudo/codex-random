# P02 V1 独立复算与反例

审查者 /root/research_repro，责任人 /root/p02。版本 370e8278ff92997f138c33c78c665845073e24c8。Linux x86_64，CPython 3.12.14，独立验证使用 NumPy 2.3.5。对全部 15 个项目文件核对 Git blob ID，SHA-256 清单摘要为 66d2120ccb300eed9fa28f130757afd16b803a453a8126145fcf6ffc4f07e355。

在项目目录运行 PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -v，10 项通过。python -B study.py --out /tmp/review-research_repro/P02/reproduction.json.gz 重现完整数据，压缩文件 SHA-256 与存档均为 c4a211172694f7256c78a9d8f9a1c0cd009f579c581debde8a8284f8c4e7f733。

独立运行 OPENBLAS_NUM_THREADS=1 python -B /tmp/review-research_repro/P02/challenge.py "$PWD"。以填充边框的二维数组和四个切片实现冻结活跃集倾倒，主链的稳定化也使用该程序。逐项精确重现 1,152 行的盘面摘要、两个坐标、两处各五项测量。7/11/15 的逆序/可比对分别为 2/38、1/50、1/62。换用验证开始前固定的连续四个质数种子 257、263、269、271，另跑 1,152 对，得到 2/42、0/39、3/61。小盘及大盘达 2%，中盘从 1/50 变 0/39。两批都满足“至少两种尺寸”的样本判据，但达标尺寸更换，不能当作尺寸顺序或总体概率。本项为附加验证而非替换原采样。

**中等严重度，自定义实验的驱动链可完全重复。** 在 Python 标准库中正负同绝对值整数具有相同 Random 初态。study.py --sizes 5 --seeds -17 17 --samples 32 接受两个不同整数，所有 32 个成对盘面摘要完全相同，31 个探针对子不同。期望对不同种子生成不同实验驱动轨迹。这会让呈现为两个链的试验共享所有底盘，影响用户对重复独立性的判断。请 /root/p02 对实际种子规范化后检查冲突、限制非负种子，或采用标签派生不碰撞的驱动种子。登记正种子未受影响。V1 对登记实验可通过；对自定义种子独立运行不作无保留通过。

可复算脚本、完整输出及摘要在 /tmp/review-research_repro/P02/。
