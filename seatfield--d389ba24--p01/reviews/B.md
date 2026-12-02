# seatfield · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `24b6efbc8659827f55b5c8e857901cad473517750d8086a602ebee9210a1e2bd`。

## 主实验与方法审计

书面协议规定中反射（0.65）、24 个房间、两圈各 8 个留出位置，以逐房平均残差能量及改善间数共同决策。检查 `locations` 的几何偏移和 `fit` 的实参：单点只读取中心，五点读取中心和四个轴向校准点，拟合不读取任一斜向环点。房间内的两个环不独立，主统计确实先在房间内等权聚合。共同参考直达延迟、FIR 长度、每位置 ridge 与同一房间脉冲条件支持该配对比较。模型借用已知的直达距离和增益，未经实际录音验证。

运行 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`（5/5），再执行 `OPENBLAS_NUM_THREADS=1 python -B experiment.py --out /tmp/b-p01`。重算的两个 CSV、两个 JSON 和三个 WAV 逐字节等于 evidence 同名文件。中反射的单点、五点误差为 0.633605、0.554038，改善 12.5578%，24/24 间改善，达到两个预设门槛。中心位置自身由 0.455700 升至 0.503150，两圈半径 0.10 与 0.40 m 的单点/五点分别为 0.579965/0.528853 和 0.687245/0.579224。

## 实质差距与可复算反例

以五个训练点拟合**一个**常数增益，保留同一延迟、正则化和留出集合。这种校正的跨房均值已降至 0.591060，优于中心 FIR；五点 FIR 仍能进一步降至 0.554038。建议列出这个基线及中心代价，让读者区分总增益调整与频率选择性滤波的贡献。它是评审后对照，主假设无需改写。

```python
from statistics import mean
from seatfield import Room, locations, DIRECT, RIDGE, identity, score
loss = []
for seed in range(100, 124):
    room = Room.sample(seed)
    h = [room.response(point, .65) for *_, point in locations(room)]
    gain = sum(v[DIRECT] for v in h[:5]) / (sum(v @ v for v in h[:5]) + 5 * RIDGE)
    loss.append(mean(score(v, gain * identity())['error'] for v in h[5:]))
print(mean(loss))
```

建议纳入 V2 后再核对基线与主实验的边界、输出和解释。
