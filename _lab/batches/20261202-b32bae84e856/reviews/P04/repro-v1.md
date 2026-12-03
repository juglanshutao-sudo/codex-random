# P04 独立复现与反例评审 · 第一轮

评审 C 从冻结提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56` 的项目子树单独归档，在临时目录运行命令。本记录只评估该提交。实际运行环境为Linux 6.18.64 x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，Matplotlib 3.10.8，Agg 后端，OPENBLAS_NUM_THREADS=1。依赖已安装。

```sh
project=tube-fall--b32bae--p04
review_dir=$(mktemp -d)
git archive --prefix="$project/" 9cc3d20bbbdddd8d12af172b06e40a76eff75e56:"$project" | tar -xf - -C "$review_dir"
cd "$review_dir/$project"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
```

## 重建、数值与图

```sh
python -B v0.py > ../v0.txt
python -B test_physics.py
python -B reproduce.py --out reproduced
python -B run.py row 0.89
python -B run.py measure examples/ma_glycerol.json
python -B run.py measure examples/lab_interval.json
```

9 项自测通过。V0 终端记录与原记录逐字节相同。reproduced/ 中的 1 个 CSV、3 个 JSON、1 张图也逐字节相同。12 行复算源为归档引用的论文转录汇总表。没有独立计时原始样本。本轮检查从该表到图表及摘要的计算。

- 小直径比的 3 组，Stokes 和五次式的中位绝对误差分别为 63.57310% 与 4.589034%。强限域 5 组的五次式误差全部高于 100%，中位数 335.50458%。
- 单行 λ=0.89 的 1/k=0.00765607，五次式速度比为 0.07012507，故 μ估/μ参考=9.159414，误差 +815.9414%，输入矩形允许的黏度比为 [8.32005, 9.93416]。Ma 测量样本复算到 1.60887 Pa·s，整管行程包含触底。作者没有从此行确定端部偏差的大小。
- 实际打开重建的 1680×855 图。左图的 λ≈0.41 观测偏离两条壁面修正线；λ≥0.80 的五个点亦明显低于五次式速度比。右图标有 1 倍和 2 倍参照线，可以辨认强限域组五个绿色点均高过 2 倍线。SHA-256 为 `5905352c726522c9365536b6be1ba2053aea99328c240383a599c9c8eb377429`。

## 独立压力条件：三项长度共用同一把尺

在教学记录中令 d、D、L 均有 1% 相对半宽，密度和时间无误差。首先运行软件的输入盒；随后假定三个长度仅受同一把尺的比例误差影响，一起乘 0.99 或 1.01。整套几何按比例放大时 λ 恒定，μ 正比于 d²/L，因此黏度仅按同一比例变化。两个端点即可给出这个相关误差模型的精确范围。

```sh
python - <<'PY2'
from pathlib import Path
import json,subprocess
c=json.loads(Path('examples/lab_interval.json').read_text())
lengths=('d_mm','D_mm','L_mm')
c['halfwidths']={k:.01*c[k] if k in lengths else 0 for k in c['halfwidths']}
for scale in (1.,.99,1.01):
    d=dict(c)
    for k in lengths:
        d[k]*=scale
    if scale!=1:
        d['halfwidths']=None
    p=Path('../scale.json')
    p.write_text(json.dumps(d))
    r=json.loads(subprocess.check_output(['python','-B','run.py','measure',p]))
    print(scale,r['lambda'],r['faxen_Pa_s'],r['input_box_bounds'])
PY2
```

名义黏度 1.1007122653 Pa·s。独立变化的输入盒给出 [1.0681268230, 1.1341783655] Pa·s；同尺缩放精确范围为 [1.0897051427, 1.1117193880] Pa·s，λ 始终为 1/6。输入盒包含该相关路径的全部值，区间宽度约为实际共同尺度路径的三倍。此结果核对了 README 对输入盒几何和未建模协方差的说明。未发现从转录数据到主结论的复算差异。
