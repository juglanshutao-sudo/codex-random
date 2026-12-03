# P01 独立方法评审 B｜外部平台观测受模拟真值校验阻断

评审提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56`。对象 `contact-pulse--b32bae--p01`。评审人角色为独立方法与实现核查。实跑使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

先在仓库根目录导出固定对象，再在临时目录执行下文命令。任务依据为同提交的 `_lab/batches/20261202-b32bae84e856/briefs/P01.md`。

```sh
review_tmp=$(mktemp -d)
git archive 9cc3d20bbbdddd8d12af172b06e40a76eff75e56:contact-pulse--b32bae--p01 | tar -x -C "$review_tmp"
cd "$review_tmp"
```

**判定：需修订外部数据入口。** 四方案的模拟结果可以复现。外部实验员指定合理的搜索窗时会被配置中未参与本次实验的模拟真值拦截。

## 设计与独立核算

`OPENBLAS_NUM_THREADS=1 python -B experiment.py --config example.json --out fresh` 退出 0。`python -B verify.py --evidence evidence -v` 返回 `Ran 6 tests ... OK`。重建的 design_comparison.csv、fits.csv、observations.csv 与归档逐字节相同。协议为每个方案两支探头各 16 次，同编号模拟共享测量噪声。平台等待时间不计入预算，故该比较仅支持固定读数预算。

从逐重复结果重新分组得到以下原始计数。末列仅在两端均有阈值穿越的重复中取中位数，单位 m²·K/W。

| 条件 | 方案 | 覆盖 | 两端穿越 | 中位宽度 |
|---|---|---:|---:|---:|
| 主热流 | 同侧平台 | 40/40 | 0/40 | — |
| 主热流 | 跨侧平台 | 35/40 | 40/40 | 0.000443489223777 |
| 主热流 | 同侧瞬态 | 37/40 | 40/40 | 0.000954693162018 |
| 主热流 | 跨侧瞬态 | 37/40 | 40/40 | 0.000793856980748 |
| 弱热流 | 同侧瞬态 | 40/40 | 4/40 | 0.0195513468238 |
| 弱热流 | 跨侧瞬态 | 38/40 | 4/40 | 0.0300278731146 |

另以双侧平台两温升的均值差消去 B，16 对独立同方差测量给出标准误差 σ√(2/16)/q。远离两条零边界时，95% 剖面宽度为 `2×1.959963984540054×0.08×√(2/16)/250 = 0.000443489223791897`，与数值剖面差约 1.5×10⁻¹⁴。弱热流两行条件中位数各来自 4 次，不能外推至全部 40 次。

## 失败输入与原始输出

在 0–0.002 m²·K/W 窗内构造真实 R=0.0005、B=0.003 的 16 对无噪声稳态观测，采用配置原有材料、通量及测点。以下命令只改变一次模拟真值。

```sh
python -B - <<'PY'
import json, subprocess, sys
from pathlib import Path
c = json.loads(Path('example.json').read_text())
first = 250 * ((.012-.004)/1.8 + .0005 + .018/3 + .003)
second = 250 * ((.030-.016)/3 + .003)
Path('external.csv').write_text('probe1_K,probe2_K\n' + f'{first},{second}\n' * 16)
for simulated in (.004, .0001):
    Path('review-config.json').write_text(json.dumps(dict(c, R_search_max=.002, R_m2K_W=simulated)))
    p = subprocess.run([sys.executable, 'experiment.py', '--config', 'review-config.json',
                        '--fit', 'external.csv', '--side', 'cross', '--stage', 'plateau',
                        '--out', 'review-output'], capture_output=True, text=True)
    print(simulated, p.returncode, p.stderr.strip() or json.loads(p.stdout)['R_fit_m2K_W'])
PY
```

```text
0.004 1 Input or fit error: R_search_max must exceed the simulated contact resistance
0.0001 0 0.0005
```

成功时的原始记录另含 B=0.003 及 R 区间 [0.00027825538809632427, 0.0007217446118955472]。在尚未区分模拟与外部观测时，`experiment.main` 调用 `thermal.validate`，其中要求模拟 R 低于搜索上界，瞬态入口也会再调用同一校验。

**复验条件。** 两份配置都应在外部观测模式生成同样的拟合值与区间。对需要作真值覆盖检查的模拟数据，继续验证生成真值与搜索窗的关系。
