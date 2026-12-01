# P01 复现与反例评审

评审人：独立复现实验员 B，2026-12-01。对象为 V1 冻结提交 `75eb7217f83e69b0000564e9fb673804d0bdc9c3` 下的 `section-sphere-inversion--228c491e5f--p01/`。环境为 Linux、CPython 3.12.14。

**裁决。** 预注册的四个有限条件均支持双校正主张。单份数据区间的覆盖率另受大球丰度影响，稀有大球条件下其实际覆盖率可显著低于 95%。

## 实际重跑

```sh
cd /workspace/review-b/section-sphere-inversion--228c491e5f--p01
export PYTHONDONTWRITEBYTECODE=1
python3 spheres.py study --out /tmp/repro-b-75eb7217-p01
diff -rq evidence/study /tmp/repro-b-75eb7217-p01
python3 -m unittest -q
python3 spheres.py simulate --small 1 --large 2 --fraction .25 --n 800 --seed 109000 --path centers --out /tmp/repro-b-75eb7217-p01-example.csv
cmp evidence/profiles.csv /tmp/repro-b-75eb7217-p01-example.csv
python3 spheres.py infer /tmp/repro-b-75eb7217-p01-example.csv --small 1 --large 2 > /tmp/repro-b-75eb7217-p01-infer.json
cmp evidence/sample-inference.json /tmp/repro-b-75eb7217-p01-infer.json
```

正式输出的六个文件及两个样例比对均返回 0，七项单元测试通过。样例的 800 个剖面有 291 个越过阈值，推得母群比例 0.265841。正式输出含两条路径各 3,200 次重复，另含 800 次压力试验。

我从 `repetitions.csv` 逐行取 `q=tail_count/n`，独立计算 `w=min(1,q/sqrt(1−1/R²))`、`p̂=w/(R(1−w)+w)`，其中 R=b/a。每组将双校正的 200 个平方误差之和除以朴素估计的平方误差之和，再开平方。按协议顺序，四组中心位置模拟的 RMSE 比为 0.1482811541、0.2902063495、0.0685674838、0.1040278204，均低于 0.70。作为对照，登记条件之外 R=1.5、p=0.25、n=800 的该比值为 1.131596。

## 独立反例与整改建议

固定 R=2、n=800，只把三维真实大球占比调为 0.0001。枚举全部可能的尾计数 k，对项目返回的 Wilson 区间判断是否包含真值，再用二项概率加权。以下命令可复查这一边界。

```sh
python3 -B - <<'PY'
import math
from spheres import interval
p, n = .0001, 800
q = 2*p/(1+p) * math.sqrt(.75)
covered = []
for k in range(n+1):
    ci = interval(k,n,1,2)
    if ci is not None and ci[0] <= p <= ci[1]:
        covered.append(k)
print(covered, (1-q)**n)
PY
```

仅 k=0 时覆盖，精确覆盖率为 0.87060909。k=1 时反演下界已达 0.000127432。相同样本量与粒径、p=0.25 时精确覆盖率为 0.951116。建议给示例中的“95%”加上“名义”，并发布固定 n 的丰度—覆盖率曲线或若干可手工核查的稀有丰度点。该反例影响单份测量的不确定性解释，四组登记 RMSE 判断保持成立。模拟没有给出真实材料、厚切片和相关剖面下的覆盖率。
