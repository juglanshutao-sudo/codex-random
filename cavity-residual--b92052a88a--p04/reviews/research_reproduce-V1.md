# P04 V1 独立复现与反例审查

审查人 /root/research_reproduce。冻结提交 4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a，由 snapshot.py 提取此槽已跟踪文件。环境为 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。核对了本槽 selection.json 约定。所有命令在独立副本执行，未修改交付实现。

## 实测结论

默认五场景、收费次数及归档图版均可重放。在确切可解、合法的二片模型上，冻结入口将实际误差超过目标 5,555 倍的状态报告为同时达到真实误差与收缩上界目标，运行输出须能区分浮点阈值和可支撑的准确度。

打开 strong-convergence.png 的首轮观察为：普通迭代在预算内误差缓降，Anderson 图先后越过各条阈值，随后到达浮点平台；残差、界、误差及目标线可分辨。实跑 `python cavity.py run examples/strong.json --out strong` 后，目录与 demo/strong 字节一致，包括 case、summary 及全部状态。用 `python figure.py strong plot.png` 重画后与 demo/strong-convergence.png 字节相同。`python -B verify.py` 通过全部 800 行、守恒、收缩上界、成本和回退。归档强交换场景的 Anderson 首次残差达标为 15，首次 LU 误差及界达标为 21。

## 自设挑战与独立真值

```sh
cat > precision.json <<'JSON'
{"F":[[0,1],[1,0]],"rho":[0.99993133544921875,0.99993133544921875],"emission":[100000000000,100000000000]}
JSON
python cavity.py run precision.json --budget 10 --memory 4 --target 0.00001 --out precision-run
python - <<'PYTHON'
import json, csv
from fractions import Fraction as F
row=next(r for r in csv.DictReader(open('precision-run/trace.csv')) if r['method']=='anderson' and r['products']=='3')
x=F.from_float(json.loads(row['J'])[0])
true=F(10**11)*131072/9
print(x, true, abs(x-true), row['error_inf'], row['residual_inf'], row['bound_inf'])
PYTHON
```

输入的反射率恰为二进有理数 1−9/131072，无输入小数舍入问题。两个分量均有解析解 13107200000000000/9。第 3 步保存的每个分量为 2912711111111111/2，实际误差恰为 1/18≈.0555556。程序给出的 error_inf、residual_inf、bound_inf、oracle_residual 全为 0，condition_inf=29126.1111，first_true=first_bound=first_residual=3。该量级 float64 相邻点相距 .25，目标 1e−5 对此模型实际不可表示。

冻结 README 已说明极近舍入地板时的数学局限，但当前用户通过命令得到的摘要与 CSV 仍只有肯定达标的数字，甚至 independent LU 的 residual 也是 0。位置为 cavity.py iterate 的 residual/error/bound 和 run 的首次达标分类。可接受方案为明确记录数值阈值与可信性，标示这类低于可解析精度的目标，或采用独立较高精度误差证书。验收应在此复例上给出可机器读取的不确定/未获证状态，保留冻结五场景的研究结果，核对真实可达的小尺度目标。与解析同心球等参照相比，本测试只用等面积面片且有已知精确解，可以单独核验求解器精度，没有对任意实际几何作推断。
