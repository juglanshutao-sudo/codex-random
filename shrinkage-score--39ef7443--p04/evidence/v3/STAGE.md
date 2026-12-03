# V3 · 排名翻转的实际代价

此页记录历史运行。终审发现 t₆ 矩阵代价的均值 t 区间缺少有限方差依据，引用最新结果请使用 [V4 校正表与说明](../v4/STAGE.md)。复现下述历史表格须使用本页归档的 V3 源码。

采纳文献评审的建议，以 8,400 个冻结训练集计算两向交叉损失。对 21 个强度和全部十对已拟合方法分别定义可选择的集合。网格逐次数据保存两类最优下标和选择错误目标的损失；方法对按全部可判别数据集和严格翻转的数据集分别汇总。这是评审后预先决定的描述性扩展，原主假设仍以 V0 方案为准。

```sh
python decisions.py report --archive evidence/v1 --out output/v3
python decisions.py case --archive evidence/v1 --rep 0
python docs/reviews/repro-compare.py evidence/v3 output/v3
OPENBLAS_NUM_THREADS=1 python -m unittest -v
```

用全新模拟的 V2 数据重新生成 V3，图像和两份表重现，8,400 次的五组成本及索引数组逐元素相等。[复现记录](replay.txt) · [测试记录](tests.txt) · [源文件快照](source.tar.gz)

控制包含逐矩阵 Cholesky/solve 体系与 SVD 结果对照，另用手设的严格翻转、并列、单边无穷、双边无穷、空子集核验分类、代价和分母。单次查看命令使用严格 JSON，可作为后续分析的输入。“infinite” 表示正无穷，null 表示该方法对两个预测均不可用。
