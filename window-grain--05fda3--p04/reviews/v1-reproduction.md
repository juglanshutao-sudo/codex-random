# P04 圆窗里的点 · 独立复现与反例初评

评审 C `/root/research_reproduction`，向 `/root` 回报。批次 `20261202-05fda3b412`，无 Dot。未参与候选设计和开发。冻结提交 `ab7789a1f28111e1e0def91bc3c8317ae03723af`，取自 `05f-freeze-ab7789a1f2/window-grain--05fda3--p04`。实验在 `/tmp/05frepro.Ta00IY` 副本运行。Linux 6.18.64 x86_64，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

**结论**　原始逐窗计数、8 个确认上界和主结果图全部重现。大半径跨缝图也与独立面积计算相符。自定义运行中的部分有效观测会被固定纵轴裁掉。

## 冻结实验重放

阅读 README、DESIGN、证据索引、`window_grain.py`、`v0_check.py`、`check_lenses.py`，核对 `run.json` 和逐窗数组维度。目标是以图为重复单位检验格内抖动与同 N 均匀点的方差差异，并核验裁边、跨缝和固定 N 理论。

```sh
python -B v0_check.py
python -B -m unittest discover -s tests -v
python -B window_grain.py scan --out "$OUT/replay"
python -B check_lenses.py "$OUT/replay" > "$OUT/lenses.csv" 2> "$OUT/lenses.txt"
python -B window_grain.py inspect examples/seam.csv --radii .11 .45 --windows 65536
```

V0 数值积分与解析方差差 .000028804。V1 三种尺寸各 32 对图，主区间 8/8 个同时上界低于零，预设诊断 0 个警报。三项 NPZ、三个主 CSV、主图、透镜审计 CSV/日志、示例与 V0/主日志均与冻结版逐字节相同。`run.json` 唯一差异为输出目录。6 项作者测试通过。[逐文件散列及测试输出](evidence/P04-replay.txt)

## 新评估

`python -B evidence/P04-check.py "$PROJECT" "$OUT/replay"` 生成五点图，含三个跨水平/垂直接缝的近邻。对每无序点对，累加九个镜像的圆交叠面积，独立得 E[n²]，并用公开 `inspect` 的 262144 个窗（种子 671）比较。r=.15、.25、.45、.5 的解析方差分别为 .571035699、1.353285781、1.646967987、1.357498159，实测与解析差依次为 .004995359、.004217819、.000489009、−.002222814。这覆盖作者逐图透镜公式以外的大窗。另从原始整数计数的和与平方和重算每批方差，以配对图差、`t.isf(.05/8,31)` 重算 8 个同时上界，最大绝对差为 5.68×10⁻¹⁴，全部低于零。[脚本](evidence/P04-check.py) · [新实验数值](evidence/P04-check.txt)

**C-P04-1，中低，待项目负责人修正、C 复验。** `window_grain.py:149` 为所有输入固定下排 `ylim(.50,1.07)`。运行 `python -B window_grain.py scan --sizes 6 --maps 3 --windows 8 --scales .15 .5 1 2 --fractions .5 --out "$OUT/small"`，最小尺度 r/a=.15 的四个实测均值比均为 1.1789255，占结果表 20 个点的 4 个。实际打开输出 PNG，下排四条线在上框截断，图中读不到首个半径的值。默认主运行的 96 个比值均落在显示范围。建议让下排纵轴在必要时扩展，保留原有跨模型尺度一致性，并对重绘图核查所有数据点可见。[复现 PNG](evidence/P04-clipped.png) · [对应原始表](evidence/P04-clipped-data.csv)
