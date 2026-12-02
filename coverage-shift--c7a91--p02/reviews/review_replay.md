# P02 独立复现与反例审查

审查任务为 `/root/review_replay`，项目号 `20261202-c7a91-P02`，受审提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。用 `git ls-tree -r` 取得项目文件的 Git 对象哈希，逐文件用 `git hash-object` 验证后复制到独立临时目录。以下命令以该项目目录为工作目录。复现使用 Python 3.12.14、NumPy 2.3.5 和 Matplotlib 3.10.8，使用 SciPy 的项目运行在 1.17.0。

## 实验与判定

```sh
python -m unittest -q
python study.py run --out rep-main
python study.py replay --shift 1 --block 0 --out rep-block
```

7 项单测通过。`rep-main/blocks.csv` 全部 1,600 行与 `evidence/study/blocks.csv` 对应，SHA-256 为 `a14f24c8bab1a3b5fa7b99a3ad1962e7ab6bf3641df4205c40b6f0fa9f980f0f`。两份报告 JSON 内容相同，图像逐字节相同。单块回放的 512 个目标与 `evidence/demo/targets.csv` 对应。按 `protocol.json` 和 `study.py` 的三个下界分别为 0.178000、0.907253、0.997598，超过 0.05、0.89、0.99，登记场景支持联合假设。δ=0 两方法都覆盖 0.901768。δ=1.5 时有限区间比例降至 0.928389，展示有限性门槛的适用边界。

## 可复现问题：等权重换单位可能改变分位数

```python
from conformal import radii
for c in (1., .01, 1.1):
    print(c, radii(list(range(1,20)), [c]*19, [c], .9))
```

冻结的 `conformal.py` 依次返回 18、19、19。十九个有限分数加一个无穷远分数共二十个等权观测，0.90 下分位数总是第十八个。累积浮点误差使 `searchsorted` 在同一概率边界越过一个得分，影响直接使用核心函数且权重采用统一比例单位的使用者。登记零迁移权重都为 1，且每块有 256 个校准样本，冻结主结果可继续复用。

建议对等权校准和等权目标的情况使用稳健的秩计算，并为一般权重明确临界质量的舍入约定。修订需复测上述三个尺度、相近但数学上确实跨界的两侧输入、V0 有理数参考，以及完整注册输出。复现限定同一 NumPy/SciPy 环境与此生成模型。
