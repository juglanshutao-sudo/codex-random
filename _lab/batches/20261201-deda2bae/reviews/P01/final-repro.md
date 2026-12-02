# P01 V3 最终独立复现

实际 task ID `/root/science_repro`，独立评审丙，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。冻结 commit `2790c69df309f65b785bc266121755d516ed47ce`、项目 tree `5a9e4fbe0aecfc5bb502af7565d2fa09c7bba09b`。从 `/workspace/intake-deda/snapshots/P01/2790c69df309/slewbound-quadrature--deda--p01` 运行，`d=/tmp/independent-deda/p01v3`；V1 条件与结果保留于同目录 repro.md。

## 实跑与原反例

```sh
python -B -m unittest -v
python -B experiment.py --out "$d/full"
cmp evidence/runs.csv "$d/full/runs.csv"
cmp evidence/summary.json "$d/full/summary.json"
python -B verify_plan.py > "$d/planning.csv"
cmp evidence/planning-runs.csv "$d/planning.csv"
python -B slewbound.py examples/priorities.csv --floor 0 --ceiling 4 --slew 1 --width-budget 91/10 > "$d/plan.json"
cmp evidence/priorities.json "$d/plan.json"
```

13 项测试通过，四处双文件核对返回 0。原 576 组积分数据及汇总逐字相同。再跑 repro.md 内种子 94071 的半单位网格线性规划，40 段的 80 个极值仍一致；带符号读数的独立例仍给 −11/4、11/4。新表 planning.csv 有 212 个条件，实测最大误差 1.77636e−15，SHA-256 为 `0477af9226fea5fdcb390ca211785605352608d57afa23d9b782436e0f768a32`。

## 额度临界点

实际 CLI 对预算 91/10 选 t=7，最坏读数 6/5、剩余 181/20。将此点拼回原始样本、重跑 solve 得到同一宽度。改选原宽度最大的段，在 t=5/2 读取其最坏的 5/6，则剩余达 55/6，高于预算。另用 budget_plan 对固定原始观测 [(0,0),(5,0),(9,2)] 逐项挑战能否取等号。量程 [0,4]、L=1。以下为真实输出。

| 预算 | 状态 | 所选时间 | 最坏剩余 |
|---|---|---|---|
|45/4|already_met|空|45/4|
|181/20|achievable|7|181/20|
|9049/1000|achievable|7、5/2|209/30|
|209/30|achievable|7、5/2|209/30|
|20897/3000|unachievable|7、5/2|209/30|

**判断**　在独立先验正确、每个原始缺口最多补取一个精确的等成本中点读数时，支持按保证收益给出达标的最小点数。允许同段多点、任意补测时刻、读数噪声及实际缓存可用性超出此次证明和实验。
