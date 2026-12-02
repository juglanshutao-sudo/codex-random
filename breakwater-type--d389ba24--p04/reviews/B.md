# breakwater-type · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `ea42e0c61cde7979e51c75a2f9af6f80d89e7bc8dc4a1f4358109bafa75cba48`。

## 主实验与方法审计

前驱动态规划以非末行余宽平方、正负断点增量为可加目标，旧集合的常数项不影响最优性；主指标以对称差计算，计入增删两端。各方法从相同的最优原稿出发，修改版共享长度、宽度和修改位置。无训练、调参链或测试文本泄漏。两种方向以 ±4 选取但受下界截断，共 2160 组中 2082 组确实变长/变短，另 78 组保持长度，作者披露了此处理。读者、真实编辑链、字形与 CJK 排版不在估计范围。

运行 `python -B -m unittest -v`（4/4）、`python -B breakwater.py examples/before.txt examples/after.txt --width 16` 和 `python -B experiment.py /tmp/b-p04`。trials.csv 与 summary.json 同原件逐字节一致。自由最优累计 880233/10242（余宽平方/变更），λ16 为 906956/4696；主假设的 54.15% 和 3.04% 可重现。

## 同质量择优基线

预设 λ0 同分选择左前驱，实用自由最优可以在质量完全相同时优先保持断点。单段至多 89 个内部位置，整数余宽目标，相当于令 λ=1/128。实算累计余宽仍为 880233，变更降到 9798；λ16 以该同质量基线为参照，变更减少 52.07%，主结果方向及门槛均保持。建议补同质量基线，避免把同分选择的贡献也解释为接受了排版质量损失。

```python
import random
from experiment import PROFILES
from breakwater import optimize, measure
quality = churn = 0
for population in PROFILES.values():
    for seed in range(40):
        lengths = random.Random(seed).choices(population, k=90)
        for width in (32, 48, 64):
            old = optimize(lengths, width)
            for pos in (11, 45, 78):
                for delta in (-4,4):
                    new = lengths.copy()
                    new[pos] = max(1, new[pos] + delta)
                    cuts = optimize(new, width, old, 1/128)
                    a, b = measure(new, width, cuts, old)
                    quality += a
                    churn += b
print(quality, churn)
```

建议 V2 复核等质量择优和总量、分层结论。
