# P04 独立复现与反例

审阅者 /root/p11，快照 4941a230143e32ddcd4316ed6702da0417ae6750，项目 urn-collision--fen--p04。在冻结项目目录以 Python 标准库运行以下命令。

```sh
python3 -m unittest discover -v
python3 collision.py sweep --out /tmp/fen-p11-review-p04
sha256sum evidence/summary.csv /tmp/fen-p11-review-p04/summary.csv
sha256sum evidence/curves.csv /tmp/fen-p11-review-p04/curves.csv
```

7 项测试通过。重跑 7 个案例 × 3 个种子 × 61 个抽数，共 1,281 行。summary.csv 的两份 SHA-256 都是 0225754744cf343ab76b23792a8b7fe0c91dabe6e9b9af9355e14b2bb2116dd1，curves.csv 的两份均为 c4b64ae26c8b38e4cd081d625e9e938721111fd38a5bb6c8b51e22cb345ef22c。均匀 365 类最坏误差 +0.0103468423，单热点 −0.1678887771。21 条模拟曲线的最大偏差为 0.0208074074，低于同时界 0.0259487994。

独立生成 100 个小概率模型，使用 random.Random(909)，每例类别数 randrange(1,8)，各权重 randrange(1,9)。逐例枚举所有有序无重复类别序列，以其权重积除以总权重的抽数次方，对抽数 0…类别数+1 的各真值作 Fraction 精确比较，全部等于 Urn.exact。独立边界 [100,0,1] 在 2 抽时为 200/10201，第 3 抽为零。两组二阶矩匹配案例在两抽均为 16/27，三抽分别为 32/243、40/243，即构成 H3 的有限反例。

**通过。** 此结论限于已注册案例和实验区间。线性非均匀案例在该区间最大偏差仅 +0.009078，低于均匀 365 类的最大偏差，可用于提醒读者不应将所有非均匀性等同于热点导致的失败。当前标题、数据表和实验范围已给出相应条件。
