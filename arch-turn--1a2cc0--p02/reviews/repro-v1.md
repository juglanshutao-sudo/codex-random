# V1 独立复现与反例

评审者 /root/p12。目标版本 36eae7ec87a47ea74de1a3a848d1a8e21ccf44dd。2026-12-03 在 Python 3.12.14 中使用 README 的两个指定依赖，禁用 pip 网络索引，实际执行单几何、矩阵和 verify。原始终端记录见 [replay.txt](repro-v1-data/replay.txt)。

```sh
export MPLCONFIGDIR=/tmp/p12-review-mpl
python -m pip install --no-index -r requirements.txt
python -B experiment.py --rise-span .075 --arc-step .14 --load-step .27 --out /tmp/p12-arch-demo
python -B experiment.py --matrix --out /tmp/p12-arch-matrix
python -B verify.py
diff -qr evidence/matrix /tmp/p12-arch-matrix
python -B experiment.py --rise-span .075 --arc-step .14 --load-step .33333333334 --out /tmp/p12-arch-edge
python -B reviews/repro-v1-data/independent.py /tmp/p12-arch-matrix /tmp/p12-arch-edge
```

重新生成的矩阵和仓库内的 CSV、PNG、JSON 逐字节一致。打开 0.075 单组图后，看到绿色点沿黑线通过有圈标注的正、负折点；橙线在第四步由峰前几乎水平地连至右侧上升段。图的横纵轴和图例给出了足够单位来读出这一跳步。另一组输出明确记录 Newton 达到预算。预注册的范围限于静力、对称单自由度模型，图形不支持惯性或时间轨迹推断，README 的限定合理。

我另用 54 位十进制杆长、轴力投影、解析折点及区间二分复算，无调用项目力学函数。三种矢跨比的 3/2/1 个根与九条轨迹各一次跨过两个折点均成立；九组定荷载有六组跨枝、三组达到迭代预算。单几何和矩阵图一致。复算的逐组最大残差见 [boundary.txt](repro-v1-data/boundary.txt)。

**需修正的边界分类。** 对允许的增量 0.33333333334，最后一级超过精确第一峰约 7.53×10⁻¹²，该级真实根只能位于倒拱段。残差阈值足以让前一个分支的一个迭代点被返回为 converged/softening，并被标为 jump=True。独立求得的唯一根与该点相距 1.73 个归一化位移。固定注册矩阵结论保持成立，允许范围内自由输入的 CSV 状态和虚线却会给读者一个错误分支。建议在接受收敛时校验已知分支载荷范围，或对无法决定的折点邻域给出单独状态；保留真实迭代值、残差和未判定标志，并用相同输入复验。
