# 版本实验记录

## V0 · 复合方向

先写下方向、中间失败和闭包大小的可反驳断言，再运行 `python3 evidence/v0.py`。[事前断言](evidence/V0.md) · [原始输出](evidence/v0.txt)

## V1 · 可认证的稳定子链

Python 3.12.14，Linux，单进程标准库。实现构造、独立核验、逐层筛查和原动作回放。使用位置上的牌而非构造器的目的地映射表示，以 BFS 真实枚举小群，从 27 份生成集逐一检查全部候选，共 1,039 个目标。所有阶、结论和可达目标的展开回放都吻合。六种损坏证书均被拒。四格正例和中层失败均已从 CLI 生成并保留 JSON。

```sh
python3 evidence/v0.py
python3 validate.py
python3 measure.py
```

[验证记录](evidence/v1.txt) · [六阶梯度测量](evidence/cost.csv)。当前限制包括生成元堆积、词展开很长和 32 点上限。成本测试只覆盖转盘加相邻换位一族。V1 提交批次主写者冻结，独立评审待执行。
