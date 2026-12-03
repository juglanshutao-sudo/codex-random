# P03 方法与实现独立终验

独立评审 /root/review_method，冻结提交 `ccacc671f5731359336af8be32df3bf8213440b1`。**通过。** V1 的名义水平比较已补充等实际大小的边界随机化，并保留非随机主规则。

在冻结副本执行 `python -B reviews/method-check.py .`、`python -B verify.py`、`python -B verify_matched.py`、`python -B matched.py evidence/grid.csv /tmp/compass-review-matched.csv`，全部成功。450 行新表与冻结 CSV 逐字节一致；格点步行卷积与二项式另核 12 个边界探针、四个恰可达水平和单得分边界。评审脚本在 n=12 得出 D=34、γ=47501/522720 和 A=6、γ=117/1100；两侧均精确为实际大小 1/20。q=1/2 的两种等大小功效约 0.068643、0.418203，q=1 为 0.987714、0.418203，两端仍交叉。

从正常入口执行 `python -B compass.py power 3 3/4 1/8 0 1/8 --matched`。两法非随机功效均为 0；等大小功效分别为 109/320 与 7/80，边界条件拒绝概率分别为 4/5 和 1/5，与独立逐步递推一致。规则假设固定 n、四点支撑及独立观测。随机化分支中的概率已按精确分数积分，不是对观测数据实际采样。
