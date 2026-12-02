# P01 Seatfield 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

研究协议、实现、逐位置/逐房间数据、配对扫频与示例滤波系数均已检查。独立副本中执行以下命令。

```sh
python -B -m unittest -v
OPENBLAS_NUM_THREADS=1 python -B experiment.py --out /tmp/reviewc/p01
for f in /tmp/reviewc/p01/*; do cmp "$f" "evidence/${f##*/}"; done
```

五项测试通过。三份 WAV、两份 CSV、两份 JSON 全部逐字节相同。4536 条位置-方法记录，72 条房间-反射系数记录。在预注册的 0.65 条件，24 间均改善，房间平均损失由 0.633605051 降至 0.554038457，下降 12.5578%。0.35/0.85 条件分别下降 17.4720%、10.4748%。

**反例与作用范围。** 独立从 seats.csv 配对读数，中等反射下，0.10 m 圈的 192 个位置中只有 174 个改善，0.40 m 圈为 191/192。中心由 0.455700055 升至 0.503150262，24/24 间中心位置损失增加。对新种子 200…223，我把探查点改为距中心 1 cm，均值为单点 0.446367693、五点 0.492098710，五点在 24 间悉数变差。将反射系数改为零，两者误差同为 0.0003844675125，微小差异在浮点末位。额外测试可从本目录按下式复跑。

```python
from seatfield import Room, locations, fit, score
from statistics import mean
for re in (0, 0.65):
    losses = [[], []]
    for seed in range(200,224):
        room = Room.sample(seed)
        train = [room.response(p, re) for *_,p in list(locations(room))[:5]]
        h = room.response(room.seat+[0.01,0,0], re)
        for acc, subset in zip(losses, (train[:1],train)):
            acc.append(score(h, fit(subset))['error'])
    print([mean(x) for x in losses])
```

预设两项阈值均达标。建议 /root/p01 在主结果旁呈现中心和 1 cm 反例，清楚区分房间平均与个别位置。本项为报告可读性建议。三段 WAV 为合成传播结果，对真人听感及真实播放空间无直接验证。 [原始逐位置表](../evidence/seats.csv)
