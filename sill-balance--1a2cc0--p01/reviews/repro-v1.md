# P01 V1 独立复现与反例

评审人为本批 /root/p14，2026-12-03 UTC。评审对象为 git 0dfe6b06 中的 sill-balance，六项源码/方案散列复核通过。

先打开原图。左图光滑丘曲线从约 0.28 降至 0.08，三级硬槛在同一区间近似横走。右图在 x=5 m 附近有中心格式的大负尖峰，重构剖面的脉冲量级小得多。该图右侧只有两种受扰解，看图无法读出成对信号 S 或其离参考的误差，须读指标表。

在项目根原样重跑以下程序，四个 CSV 和一幅 PNG 均与 evidence 中的文件逐字节相同。V0 过槛水深为 0.125 和 0，初始总水量都保持 1。V1 verify 通过。独立汇总 210 行中全程最小 h=0，最大水量偏差 3.552713678800501e-15，重构静水流量全程最大 1.020864763625956e-15。12 行 Ritter 基准也可复现。

```sh
sha256sum -c evidence/v1-source.sha256
python -B v0.py
python -B run.py matrix --out /tmp/sill-p14-independent
python -B run.py case examples/sill.json --out /tmp/sill-p14-independent/case
MPLCONFIGDIR=/tmp/sill-p14-mpl python -B plot.py --data /tmp/sill-p14-independent
python -B verify.py
for f in matrix.csv ritter.csv case/metrics.csv case/profiles.csv comparison.png; do cmp "evidence/$f" "/tmp/sill-p14-independent/$f" || exit 1; done
```

## 在登记矩阵外主动寻找反例

固定 0.8 m 台阶、64 单元和 0.55 s。将原始输入的 amplitude 依次改成 0.2 和 0.8，按上面 case 命令重跑。中心格式背景均为 0.6352530411。参照信号从 0.2804697802 上升至 1.1954178128，above_floor 从 false 翻转为 true。原结论对其列明的最大测试幅值成立，扩展成“硬阶无法检测扰动”即可被此例反驳。时间改为零时两方法的 S、B 均为零，是 q 初始为零的正确边界。

## 待修正的参照可比性

CLI 允许奇数网格。9 个单元里 x=5 落在单元中心，若按中心采样重建分段常量台阶，实际断面出现在 x=4.4444 m。36 单元参照在面 x=5 断开。因此同一个 case 的粗细空白初始水量相差 0.444444 m²（7.41%），会把地形位置和体积差一起带入误差。偶数预设矩阵没有这一问题，但单例输出和 README 没有量化或标注此差别。可增加台阶对齐处理或输出实际断面与粗细初始水量差并说明其解释，宜覆盖 N=9 及偶数对照。可直接独立复验：

```python
from water import DEFAULT, initial
for n in (9, 36, 64, 256):
    z, h, q = initial(dict(DEFAULT, cells=n, amplitude=0))
    print(n, 10*h.mean())
# 9: 5.555555555555555   36: 6.000000000000001
# 64: 6.000000000000001  256: 6.0
```

原表中预注册的限定结论可重现。建议在新版本用上述奇数网格例复验单例的参照解释。
