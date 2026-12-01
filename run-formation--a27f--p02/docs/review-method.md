# 独立复核：段形成、样本选择与文件流量

审查人是批次独立方法审查员 `/root/method`，未参与此项目的设计或实现。原始审查对象为 V1 `15702eba3326cb78c094d8eb936cb2c0f0f98d45`。核对了实验预案、生成器、两个形成算法、共用合并器、稳定排序参考以及逐项 JSONL。复查在 Linux、Python 3.12.14 进行。

**比较与取样。** 每组共用同一个输入文件、M、K、记录格式和输出核验。均匀随机主条件使用 M=32、N=8192、种子 0 至 7。检查每个置换选择记录的 `lengths[1:drain_run]`，各种子合格段数依次为 126、126、126、126、126、125、127、126。合计 1008 段，段加权均长 64.097222，达到预设的 [60.8,67.2]。同一种子内的段相互关联。512 条时 8/8 两者均用两轮，513 条时 8/8 为分块三轮、置换两轮。

**提出的问题与反例。** 输入变为 1056 条、K=4，主实验中全部八个种子的置换选择都形成更少的段，却有更多的文件有效载荷读写。种子 0 的读写总和为 133120 与 133696 字节，后者增加 576 字节。末尾单段直接沿用时，携带的记录数决定该轮实际少搬多少。对外说明也需要写清第二字段决定等键的次序，外部文件须提供原位置才能保留原输入顺序。已向负责人提出这两项修改。

**修改后复查。** 查看了加有 N=1056 反例、单段沿用和外部文件次键约定的 README，以及乱序次键单测。以下命令从项目目录执行；7 项单测通过，主实验与扩展试验生成的文件逐字节符合保留结果。

```sh
python -B -m unittest -q
python -B study.py > /tmp/a27f-method-p02-main.jsonl
cmp /tmp/a27f-method-p02-main.jsonl evidence/primary.jsonl
python -B sensitivity.py > /tmp/a27f-method-p02-extra.jsonl
cmp /tmp/a27f-method-p02-extra.jsonl evidence/sensitivity.jsonl
```

另用以下推算从初始段长逐层重建各组的预期读写，全部 360 次排序的 1112 个合并层与运行计数一致。

```python
import json
from pathlib import Path

for name in ("primary", "sensitivity"):
    for line in Path("evidence", name + ".jsonl").read_text().splitlines():
        row = json.loads(line)
        runs, k = row["formation"]["lengths"], row["fan_in"]
        assert sum(runs) == row["size"]
        for level in row["passes"]:
            groups = [runs[i:i+k] for i in range(0, len(runs), k)]
            assert [len(g) for g in groups] == level["group_sizes"]
            size = 16 * sum(sum(g) for g in groups if len(g) > 1)
            assert level["traffic"] == {"read": size, "written": size}
            runs = [sum(g) for g in groups]
        assert len(runs) <= 1
```

复查版本可按 SHA-256 前 16 位定位。`runsort.py` 为 `1e5b43774493b2ac`，`study.py` 为 `92203588692e0f7a`，`test_runsort.py` 为 `d38dc55da4799e56`。两份重生成数据分别为 `75363c2b7280cd3b` 和 `bb3eed2401008251`。上述问题已关闭。方法结论限于生成数据、指定次键、形成阶段的逻辑记录容量及所测按轮合并策略。操作系统或存储设备的物理 I/O、时延及整进程内存需要单独测量。
