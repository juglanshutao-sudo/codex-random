# P04 · 文献、假设与结论审核

独立审稿人 literature。冻结版本 1d7701fe，2026-12-01 UTC，CPython 3.12.14。读取 225ebc9 的选用方案 spoke.md、冻结项目预注册、spoke.py、study.py、报告与频谱。两项预注册统计命题在指定模拟器与配对输入上均获支持。README 存在一个可定位的单位计数问题，负责人为 P04。

- Allen 测四个车轮的 140 根辐条，采用基频弦模型，列出的辐条长度覆盖 183–296 mm；结论明确说明触碰辐条的音高结果涉及一对辐条。可用于尺度和近似式的参照，无法作为本次 EI 和模态频率的校准真值。[Human Power 53 原文](https://www.ihpva.org/HParchive/PDF/hp53-2002.pdf#page=3)
- Woodhouse §5.4.3 给出圆截面弯曲刚度及张力与曲率储能，其公式 (7) 在一般讨论中用近似号。均匀简支的正弦模态恰好同时满足位移与弯矩边界条件，可独立代入 PDE 得本文的精确式。两端固支后同一正弦形式失效。[Woodhouse 原文](https://euphonics.org/5-4-3-natural-frequencies-of-a-stiff-string/)
- Geuzaine 等说明同时辨识张力、抗弯刚度和端部转动刚度需要足够模态和靠近端部的振型数据。本文将改变边界当作错误设定的压力实验，未主张实现多参数支承识别。[Geuzaine、Foti、Denoël，2021](https://orbi.uliege.be/handle/2268/259288)

```sh
python -B - <<'PY'
import csv, gzip, statistics
truth={r['case']:r for r in csv.DictReader(open('results/truth.csv'))}
spectra=[r for r in csv.DictReader(gzip.open('results/spectra.csv.gz','rt')) if float(r['amplitude'])==.005]
def e(r,field,ref): return abs(float(r[field])/float(truth[r['case']][ref])-1)
med=lambda field: statistics.median(e(r,field,'true_t_N') for r in spectra)
print('cases/geometries',len(truth),len({(r['L_m'],r['d_m']) for r in truth.values()}))
print(len(spectra),med('four_t_N')/med('string_t_N'),*[sum(e(r,m+'_d_Nm2','true_d_Nm2')<=.10 for r in spectra) for m in ['two','four']])
PY
```

观察到 27 个工况、9 个不同几何，6912 个带噪频谱，H1 中位绝对相对误差比 0.15284221536587986，H2 双阶刚度达标 4151、四阶 6764。H1 门槛 0.5；H2 为至少 90% 并严格高于双阶。该设计同时改变可用模态数和估计公式，结果解释应限于对应观测预算和估计器。没有检验真实轮上张力或现场拾音误差。现有边界反例展示 1% 残差筛选的漏检。

**文档修订。** 跨距和直径各 3 种，构成 9 个不同几何，各有 3 种张力。README 的“27 个几何”“单几何中位数”会误导希望判断几何与预拉力影响的读者。应将 27 项称为几何–张力工况，现有逐工况范围保留，H1/H2 判定无需修改。

**V3 可检验反例。** 取 evidence 表中 C14 的原始四阶频率，在独立标量回归中仅把输入长度从 0.240 改成 0.252 m，保持相同线密度。由于 y 正比于 L²，所得 T 由 800.0000 增至 882.0000 N，EI 由 0.103059947 增至 0.125270010 N·m²，最大相对残差在两次计算中均为 0。替换跨度对张力、刚度的精确倍率为 1.05²、1.05⁴。实际轮上自由跨距不确定时，即使模式和名义边界均正确，四阶拟合也无法内部诊断这类共同标定误差。可用同一频谱的成对敏感度试验展示量级。
