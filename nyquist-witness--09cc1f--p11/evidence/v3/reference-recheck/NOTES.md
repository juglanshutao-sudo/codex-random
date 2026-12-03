# 闭环重根的参考评分

乙审提供 N=1、D=s²+4s+3、K=1。特征多项式 (s+2)² 的两个根都在左半平面。旧程序因为特征根处的导数为零，把四个正确判断一律记为 wrong。[修订前实际输出](before.txt)

```sh
python -B run.py examples/repeated-closed-loop.json --out replay --methods fixed anchored_static unanchored_adaptive adaptive
python -B verify.py
```

终版在 NumPy 全多项式求根的舍入诊断触发时，使用标准库 Fraction 在已表示的系数上计算 Routh 首列符号变化。若出现零行或零枢轴，精确检查实虚部公因子有无正实根，必要时以两侧平移后的相等计数确认原半平面根数。四种方法均以 48 次采样得到 Z_est=0，参考计数 0，评分 correct。[公开 CLI 输出](after.txt) · [原始 CSV](replay/summary.csv)

回归覆盖一至八重实根、至四重复共轭根、对称非轴根以及真正的重复轴根，并测试 unknown 与 axis_boundary 的判分分支。原始研究所用的三阶题库全部有可判定的参考值。[实际回归结果](verification.txt)
