# P01 研究问题、文献、假设与可证伪性独立评审

**裁决：通过本项评审。** 任务 `20261201-8c7d55fa-P01`，项目版本 `V3-author`，审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。独立审查者 `/root/research_question`，2026-12-02 UTC。

## 预注册与运行环境

`git merge-base --is-ancestor 6bcfb106d8a3013bfbf3a4cc79de37940edc3e37 651835e631111b36228ecdf9d647b9a7a0a34d45` 返回 0。`git ls-tree -r` 显示 12 月 1 日 18:20:08 UTC 的注册提交在该项目目录仅含 preregistration.md，注册稿及评审稿中的对象均为 `8c7e596a73c7d9138d324b720963225c283524ec`。审查时以冻结 Git 树列出的每个已跟踪文件的 blob ID 逐项重算二进制内容摘要并复制至临时目录，所有摘要相符。运行目录为独立副本 `/tmp/cedar-question-9apbMn/projects/lens-contact--8c7d55fa--p01`。Linux 6.18.64 x86_64，CPython 3.12.14、mpmath 1.3.0。

## 问题与文献

Mandel 与 Agol 第 2 节式 (1) 给出了均匀源遮挡的分段几何，可作为基线。Kahan 分析细长三角形面积时要求按边排序和保留运算括号。Agol 等第 3 节式 (31)–(33) 已使用该乘积和 atan2，并讨论接触点。作者只声称测量在自己的两弓形算法中切换小角级数所减少的相消，将高精度积分用于独立求值。现有文献支持这种划分。[基线](https://arxiv.org/pdf/astro-ph/0210099) · [Kahan 原稿](https://people.eecs.berkeley.edu/~wkahan/Triangle.pdf) · [稳定角度原文](https://arxiv.org/pdf/1908.03222) · [mpmath 积分文档](https://mpmath.org/doc/current/calculus/integration.html)

## 可证伪检验和实际读数

先运行 `python -B study.py case --ratio 1/2 --k 44`。输入误差是零，已表示面积的参照为 5.2163701345×10⁻²¹，acos 输出 −3.0272714947×10⁻¹⁰，series 相对误差为 2.51991×10⁻¹⁷。改为 `--k 52` 时，理想面积仍是 1.2735278649×10⁻²⁴，已表示面积是零，三法的相对误差字段均留空。这两个样例能分别识别算法误差和输入信息丢失。

在全部 252 条原始记录上按注册条件取 s=0、k≥24、实际正间隙，得到 41 个形状。下列复核独立使用 100 位高精度扇形减三角形，代入每行中心距的 binary64 精确值。逐行和作者弦长积分的最大相对差为 3.54×10⁻³² 以下，符合 CSV 只保存 32 位有效数字的限制。series 最大相对误差 7.09217457766319×10⁻¹⁶，小于 10⁻¹⁰；acos 与 series 的相对误差中位数比为 1.9454708815602196×10¹⁹，大于 1000。三个半径比对应 5、3、2 个舍入至外切的几何输入。

以下脚本在项目目录用 `python -B -` 执行，直接读取逐行证据。

```python
import csv, statistics
from fractions import Fraction
from mpmath import mp
mp.dps=100
rows=list(csv.DictReader(open("results/sweep.csv")))
primary=[x for x in rows if x["scale"]=="0" and int(x["k"])>=24 and float(x["actual_gap_over_R"])>0]
def exact(x):
    r=mp.mpf(Fraction(x["ratio"]).numerator)/Fraction(x["ratio"]).denominator
    d=mp.mpf(float.fromhex(x["distance_hex"]))
    a=mp.acos((d*d+1-r*r)/(2*d)); b=mp.acos((d*d+r*r-1)/(2*d*r))
    return a+r*r*b-mp.sqrt((-d+1+r)*(d+1-r)*(d-1+r)*(d+1+r))/2
rel=lambda x,k: abs(mp.mpf(x[k+"_area_over_R2"])/exact(x)-1)
out={k:[rel(x,k) for x in primary] for k in ["acos","atan2","series"]}
print(len(rows),len(primary), "max series",float(max(out["series"])), "ratio", float(statistics.median(out["acos"])/statistics.median(out["series"])), "max stored oracle relative", float(max(abs(mp.mpf(x["actual_area_over_R2"])/exact(x)-1) for x in primary)))
```

## 适用范围

输入来自作者构造的均匀圆盘，半径比为 1/64、1/2、1，尺度变换是精确的二次幂。统计单位为独立几何形状，将同一形状的三种尺度重复计入会夸大样本量。证据只支持所选网格的前向相对误差，内切、次正规输出、真实光度噪声及完整文献软件仍在范围之外。

