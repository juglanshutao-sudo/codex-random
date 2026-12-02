# P03 Sun Admit 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

复核固定策略校准、各策略共用的波形和请求、逐分钟收支和配对估计，使用随附 NOAA 派生分钟 CSV，SHA-256 为 `e77a6b02629771ca67a9c7d5891fd278ec141e8eb987293b986c82f72d5a03ef`。

```sh
python -B -m unittest -v
python -B study.py --out /tmp/reviewc/p03
for f in /tmp/reviewc/p03/*; do cmp "$f" "evidence/${f##*/}"; done
python -B sunadmit.py --weather boulder --policy budget --seed 100 --ledger /tmp/reviewc/ledger.csv
```

五个测试通过。calibration.csv、runs.csv、paired.csv 与原件逐字节一致。核查 864 行，容量初始半满加累计采能，均等于末储量加溢出、基础负载、40 mJ × 重启次数及 100 mJ × 已服务请求。主条件下相对贪心少停机 2597.58333 分钟，少服务 3.22632 个百分点。相对校准固定策略多停机 221.75 分钟，换来 6.09622 个服务百分点。Boulder 的第 100 号账本 1440 行，服务 353/818，停机 0，末储量 2223 mJ。该实测输入只有一个气象日。

**边界。** 夜间无采能、小容量时自适应策略没有增加可用性。以下代码构造 60 个逐分钟请求，三策略全为 0 次服务、1 次掉电、38 分钟不可用、0 次重启。余额最初仅 90 mJ，一个任务需 100 mJ。

```python
from sunadmit import Slot, simulate
t = [Slot((1080+i)%1440, 0, True) for i in range(60)]
for policy in ("greedy","fixed","budget"):
    print(policy, simulate(t,policy,180,0.8))
```

主假设与 864 行账本复核通过。README 提供了完整研究运行命令；若单独用 CLI 重放固定策略，其 `--fixed` 默认 0.30，与 3600 mJ 预校准的 0.80 不同。建议 /root/p03 给出单次重放固定基线的完整选项，并将“实收”明确为进入储能器前的可采电能，代码将 spill 单独记账。 [配对输出](../evidence/paired.csv)
