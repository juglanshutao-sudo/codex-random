# 方法与实现独立评审 · V1

评审人 `/root/review_method`，修正负责人 `/root/p01`。审查对象为 `da0ce4eb03909394051b41ba00da8d19fb136414` 的 `ledger.py`、`experiment.py`、测试及预注册。评审使用 Python 3.12.14 在项目目录独立运行。

## 配对、指标与数值复核

```sh
git diff --exit-code da0ce4e -- ledger.py experiment.py test_ledger.py
python -B -m unittest -v
python -B experiment.py > /tmp/p01-method-independent.json
cmp /tmp/p01-method-independent.json evidence/synthetic.json
```

七项测试均通过，整个 JSON 逐字节吻合。稳定、平移、平坦条件中，均分 / 日型的隐藏小时加权 MAE 分别为 12.70801 / 2.33178、12.19845 / 22.94057、2.20879 / 14.29974。每组 12 个种子的守恒残差均为零。代码只从比评估期早的已完成小时拟合，同一试次的两种方法使用相同遮挡与上限，单小时实测不混入误差分母。尖峰形状和测试期制度由生成器指定，胜出数只解释该生成模型中的表现。预先选定的纽约客流观测核验在此版本尚缺导入脚本和结果。

## M1 · 训练与目标交界的同一瞬间出现两个累计读数

两个文件各自满足单调性，但 `reconstruct` 只验证时间先后。下面给出同一时刻历史文件为 539 ticks、目标文件为 5 ticks 的反例。三天历史已满足默认的日型样本要求。

```sh
python -B - <<'PY'
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, io, subprocess, sys

with TemporaryDirectory() as d:
    tr, ta = Path(d)/'training.csv', Path(d)/'target.csv'
    t0 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    with tr.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(('time','reading_ticks'))
        reading = 200
        for i in range(73):
            w.writerow(((t0 + timedelta(hours=i)).isoformat(), reading))
            reading += 90 if i % 24 == 0 else 1
    ta.write_text('time,reading_ticks\n2024-01-04T00:00Z,5\n2024-01-04T02:00Z,25\n')
    r = subprocess.run([sys.executable, '-B', 'ledger.py', str(ta), '--training', str(tr)],
                       capture_output=True, text=True)
    print(tr.read_text().splitlines()[-1], ta.read_text().splitlines()[1])
    print(r.returncode, [(x['estimate_ticks'], x['basis'])
                         for x in csv.DictReader(io.StringIO(r.stdout))], repr(r.stderr))
PY
```

实得输出如下。

```text
2024-01-04T00:00:00+00:00,539 2024-01-04T00:00Z,5
0 [('20', 'phase'), ('0', 'phase')] ''
```

输出仍然守恒，但它把互相矛盾的输入标记成有效日型校准。对同一表具的连续单调阶段，建议同刻要求读数相同；历史早于目标而末值大于目标首值时，也应指出复位或拼接错误。需要支持不同起算零点时，应显式说明该使用方式。复验须覆盖同刻一致、同刻不一致及先后时点倒退，验证失败时不发布报告。

**V1 判定**　稳定日型假设在固定的合成数据范围内获得支持。M1 待负责人修正、独立复验。
