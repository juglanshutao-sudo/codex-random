# P04 独立复现评审

独立评审丙（实际 task ID `/root/science_repro`，未参与该项目实现），2026-12-01 UTC。审查范围为冻结的 V1，commit `7e97d82a8455f4f4250538237e404b76beaaee11`，项目 tree `b7d4211d8ea2c3943871d5328853e72a11cd4197`。快照同级 diff.patch 的 SHA-256 为 `94b3f3d20442756a31603445852eeaca8db7492717f2d463fa3e3499174fcda7`。

运行环境为 Linux x86_64、CPython 3.12.14，实验仅用标准库。下列命令从 `/workspace/intake-deda/snapshots/P04/7e97d82a8455/pipeline-frontier--deda--p04` 运行，以 `dest=/tmp/independent-deda/p04` 保存独立输出，并设置 `PYTHONDONTWRITEBYTECODE=1`。

## 实跑与原始数据

```sh
python probe.py > "$dest/probe.csv"
cmp "$dest/probe.csv" evidence/probe.csv
python check.py
python study.py trace --scenario flip --seed 0 --policy seasonal --store-lead 2 --source-lead 3 --buffer 4 > "$dest/replay.csv"
cmp "$dest/replay.csv" evidence/flip-seasonal.csv
python study.py study "$dest/run"
sha_file="$PWD/evidence/study.sha256"
(cd "$dest/run" && sha256sum -c "$sha_file")
```

六项契约测试通过。四期探查和 120 期重放与存档逐字相同。重新运行的 seeds.csv、frontier.csv、paired.csv 与 study.json 均输出 OK。另解压 evidence/seeds.csv.gz，与新生成 3,456 条种子记录逐字核对。以 (season,2,3,4) 筛选，分别从原始种子行重建 24 对差，用 2.06865761 × 样本标准差 / √24 复算区间。

| 指标 | 均值法 | 同季法 | 配对差 95% 区间 |
|---|---:|---:|---:|
| 即时服务率 | 0.539274 | 0.989260 | [0.440327,0.459644] |
| 平均期成本 | 39.470486 | 6.721974 | [−33.624198,−31.872826] |

## 独立退化试验与脉冲

```python
from inventory import simulate, metrics
for p in ('mean','seasonal','corrected'):
    rows = list(simulate([0]*24,[0]*120,p,2,3,0))
    print(p, metrics(rows[36:]))
rows = list(simulate([0]*24,[40]+[0]*7,'mean',2,3,0))
for r in rows[:5]:
    print(r.t,r.demand,r.old_fill,r.immediate,r.backlog,r.transfer,r.retail_received,r.supply_received)
```

零需求、零缓冲时，三种策略的服务率均为 None，费用为 28（门店 16 + 中心仓 24×0.5），期罚为 0。仅第 0 期冲击 40 件时，头五期实得如下。

```text
t demand old_fill immediate backlog transfer retail_received supply_received
0 40 0 16 24 0  0  0
1  0 0  0 24 24 0  0
2  0 0  0 24 0  0  0
3  0 24 0 0  0  24 0
4  0 0  0 0  10 0  20
```

初始门店服务 16 件。第 1 期仓库转运 24 件，第 3 期到店清偿，清偿计入旧欠单。第 4 期 20 件外供到仓。核对了两段不等运输时间、在途、积欠和即期服务的区分。

**判断**　支持稳定季节的主配对比较，支持种子 0 在翻相后首个周期的反例。无需求时服务率没有定义。费用、已知季长、无限供给和完全回补是这个两级模型的边界，报告中的 24 种子均值与区间仅对应指定实验。
