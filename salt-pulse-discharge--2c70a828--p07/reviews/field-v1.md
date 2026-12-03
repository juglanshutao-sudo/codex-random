# P07 V1 独立水文与使用审查

2026-12-03，/root/p06（未参与 P07 开发）。从冻结提交 `db83f0a4ef1cf6a5400b38e9017e49e2f546bfc9` 读取该项目 18 个跟踪文件至隔离副本。在 Linux x86_64 / Python 3.12.14，从 CSV 原始读数独立复算、执行程序、重开导出；另造三条新输入检验给数与暂缓边界。没有独立现场流量或仪器读数可验证充分混合。

## 高优先问题 · 背景窗末段缺采仍签发结果

在 `saltbook.py:analyze` 中，窗口覆盖只检查整份 trace 的最早、最晚时刻；最大间隔则只检查已经过滤到背景窗起止之间的 `selected`。会遗漏跨越首尾边界且有长段落在请求窗内的实际缺口。

新输入的两侧窗为 0–10 s 和 20–40 s，允许缺口至多 5 s。先以满足采样条件的不等间距脉冲运行。三个积分段分别贡献 8、21、15 mg·s/L，解析结果是 1500/44 = 34.090909 L/s。以相同前段和峰形，再只保留后窗 20、21 s 两点，下一个实测点在 60 s。21–40 s 在指定后窗内空白达 19 s，横跨窗口终点的整个采样间隔为 39 s。V1 仍返回 0，`complete`、`flags=[]`、`max_observed_gap_s=5`，再次签发 34.090909 L/s。这个结果的结束背景证据未达到用户指定采样密度。建议将请求范围两端的缺采也纳入检查，明确真实跨界间隔和窗内缺采长度的口径，并为左端对称缺采、完整覆盖、恰好等于阈值做回归。

在冻结项目目录运行下列独立反例，临时工作目录中可重开完整 JSON：

```sh
mkdir -p field-test
python3 - <<'PY'
import csv, json
from pathlib import Path
out = Path('field-test')
cfg = dict(pre_s=[0,10],post_s=[20,40],mass_mg=1500,mass_source='defined',
           slope_mg_L_per_uS_cm=1,calibration_source='defined',
           tolerance_uS_cm=0.01,max_gap_s=5)
(out/'config.json').write_text(json.dumps(cfg))
pulse = [(0,100),(5,100),(10,100),(14,104),(17,110),(20,100),(21,100)]
for name, points in [('full',pulse+[(25,100),(30,100),(35,100),(40,100)]),
                     ('hole',pulse+[(60,107)]),
                     ('raised',pulse[:-2]+[(t,102) for t in [20,21,25,30,35,40]])]:
    with (out/(name+'.csv')).open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['time_s','ect_uS_cm'])
        writer.writerows(points)
PY
python3 saltbook.py field-test/full.csv field-test/config.json --out field-test/full.json
python3 saltbook.py field-test/hole.csv field-test/config.json --out field-test/hole.json
python3 saltbook.py field-test/raised.csv field-test/config.json --out field-test/raised.json
```

第三组抬高后窗 2 µS/cm，退出 2，带有前趋势不符、背景残差和负偏差三条诊断，签名面积 38.48936170212767 mg·s/L，流量 null。暂缓结果的原始区间账目可读。

## 独立核对实际记录

运行 `python3 -B saltbook.py samples/creek2010/SD_data.csv samples/creek2010/review.json --out creek.json`、`python3 -B verify.py`。独立脚本采用 Fraction 有理数，未导入作者程序。取标定表 7 个电导 e 和累计体积 v，用 10000v/(500+v) 得浓度，再以协方差/方差拟合。868 个实测点中两个背景窗分别取算术均值，按相邻时间差独立算 150–740 s 的 590 个梯形。重开输出核对 591 行账与原始 trace 文件 SHA-256。

| 匹配项 | 独立实测结果 |
|---|---:|
| 斜率 (mg/L)/(µS/cm) | 0.486498204787315 |
| 前锚 (s, µS/cm) | (75.5, 298.0) |
| 后锚 (s, µS/cm) | (795.0, 298.009009009009) |
| 积分面积 mg·s/L | 8395.144529131609 |
| 流量 L/s | 11911.64722096142 |

所用 100 kg 与 SD_cal.csv 页脚、10 g/L 标液及 0–6 mL 的步进一致。重算检验记录的数值一致性；原档温补注释和笔记参数的解释仍适用。作者自测完成其既有样本，未覆盖上述窗口边缘反例。

原始运行打印：

```text
creek raw 868 cal slope 0.486498204787315 anchors 75.5 298.0 795.0 298.009009009009 area 8395.144529131609 Q 11911.64722096142 ledger 591
irregular rc 0 flags [] reported max gap 5.0 area 44.0 Q 34.09090909090909
window_hole rc 0 flags [] reported max gap 5.0 area 44.0 Q 34.09090909090909
raised_tail rc 2 flags ['post_background_inconsistent_with_pretrend', 'background_residual_above_tolerance', 'below_background_excursion'] reported max gap 5.0 area 38.48936170212767 Q None
```

现场证据路径为 `/tmp/umber-p07-field-by-p06/` 下的 independent.py、raw.txt、creek.json、window_hole.csv 和 window_hole.json；上方命令可独立重建反例。建议修复窗口边缘检查后在候选版本重新验证。一条单点曲线与其自身的参考计算一致，不能替代独立实地对照。
