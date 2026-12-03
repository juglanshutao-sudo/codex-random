# P03 方法与实现独立评审 · V1

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。基线提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `34d4d0837d942c35515ae8b9e77fdd5e4e441218`。平台 Linux x86_64 6.18.64，Python 3.12.14。使用 `git ls-tree -r 49be32bb -- last-untouched-card--9b6d7c--p03` 的清单，逐个以 `git hash-object` 校验后复制到空的临时目录。以下从该目录执行。

## 冻结计数与停时

执行 `python -B -m unittest -q`（7 项通过）、`python -B experiment.py --out separate`、`diff -rq separate evidence/sweep`。五张表逐字节一致。`python -B shuffle.py examples/three.json --out three-rerun` 与 `diff -rq three-rerun evidence/three` 也一致。三张牌第 2 步的总变差、分离距离和两个尾概率依次为 1/6、1/3、1/3、1。

独立读取 multiplicities.csv 的 (每个排列频数 c，重数 z)，逐格核对 Σz=n!、Σzc=nᵗ，计算 Σz·|c/nᵗ−1/n!|/2 和 1−n!·min(c)/nᵗ。再从 touches.csv 加总 k<n−1、k<n 的历史数。150/150 行的四项分数完全等于 distances.csv，均包括尚不可达排列。相同初始牌序、步数、均匀抽牌机制下比较四个量，不涉及随机误差。七张牌首次低于或等于 1/4 的整数步数为 10、13、13、22。

另检验真正的**首次**停时。取 n=4、初始牌 0123，维护联合状态 (当前牌序，已触碰标签的位掩码)，等权对所有标签移顶并置位；首次有 3 位时就把该路径从活动池移除，按停时和末排列计数。t=3…8 每一步恰有 24 种末排列，每一种的历史数分别为 1、3、7、15、31、63。这验证了一个停止实验，区别于每个固定步数的二条边际分布。

## 优化模式的验证回执

源码使用 `assert` 执行平稳性、守恒、独立公式逐项相等及逆序最小检查。普通解释器下当前结果可信。用下列故障注入检验验证是否会在错误时闭锁：

```sh
python -B -O - <<'PY'
from pathlib import Path
import experiment
experiment.partitions_of_word = lambda t, k: 0
experiment.run(Path("bad-oracle"))
PY
```

独立公式已经会在 (2,0) 给出错误的零历史数，正常解释器抛 AssertionError。加 -O（或同效环境变量）却成功，输出“五张表”与正常副本逐字节相同，还声称“独立公式已逐项核对 147800 个排列计数”。建议将研究验收比较改为始终执行的检查，或在不支持的优化模式下明确报错，复验上面的例子应不能出具成功回执。这不改变本轮在正常模式取得的精确矩阵。
