# P04 研究问题、文献、假设与可证伪性独立评审

**裁决：通过本项评审。** 任务 `20261201-8c7d55fa-P04`，项目版本 `0.3.0`，审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。独立审查者 `/root/research_question`，2026-12-02 UTC。

## 预注册与运行环境

`git merge-base --is-ancestor 6bcfb106d8a3013bfbf3a4cc79de37940edc3e37 651835e631111b36228ecdf9d647b9a7a0a34d45` 返回 0。`git ls-tree -r` 显示 12 月 1 日 18:20:08 UTC 的注册提交在该项目目录仅含 preregistration.md，注册稿及评审稿中的对象均为 `3f8f03e50c3208a9d871c8a620ded4b57569d927`。审查时以冻结 Git 树列出的每个已跟踪文件的 blob ID 逐项重算二进制内容摘要并复制至临时目录，所有摘要相符。运行目录为独立副本 `/tmp/cedar-question-9apbMn/projects/tile-light--8c7d55fa--p04`。Linux 6.18.64 x86_64，CPython 3.12.14、NumPy 2.3.5。

## 问题与文献

Gerstner 等联合优化调色板与映射，Kopf 等优化下采样核的位置与形状。固定网格、固定色卡排除了这两个自由度，适合单独研究平均和匹配的作用。Zhang 与 Wandell 的空间色差方法用空间处理反映尺度依赖；作者将自己的 RGB 高斯模糊列为注册后敏感性实验。项目给出的 D65、sRGB 解码、Lab 参考白和欧氏 ΔE76 与所引定义相容，不能用这一实验换算实际观看距离。[Gerstner 等](https://cragl.cs.gmu.edu/pixelate/) · [Kopf 等](https://johanneskopf.de/publications/downscaling/) · [Zhang 与 Wandell](https://doi.org/10.1889/1.1985127) · [W3C sRGB](https://www.w3.org/TR/css-color-4/#predefined-sRGB) · [CIE Lab](https://cie.co.at/eilvterm/17-23-076) · [CIE ΔE76](https://cie.co.at/eilvterm/17-23-077)

## 可证伪检验和实际读数

运行 `python -B run_study.py --no-figure --out /tmp/cedar-question-9apbMn/p04-check`，得到 868 条主记录、186 个有限色卡比较，最大最优值差 2.22×10⁻¹⁶。`cmp` 对 conditions.csv 和 scale_probe.csv 均返回 0。按 sRGB 解码和中性 Lab 的标量式独立计算 128 与 188 灰的亮度绝对误差为 0.28413950 与 0.00288646，逐像素 ΔE76 均方根则为 50.12836 与 56.46997。两个次序相反，借此可以否证“减少线性亮度误差必然减少可分辨像素色差”的说法。

62 个无限色卡条件的线性组最大块亮度绝对误差为 1.09314×10⁻¹⁶。格宽 4、含黑白的 gray8 在线性平均/线性匹配下，edge-0 接缝误差为 0，edge-1 为 0.021790144。相同位置的 studio12 对齐边也有误差（0.003952342），符合两个端点必须可表示的前提。源像素平方误差按均值分解为方差加代表色偏差平方，逐候选枚举实际检验了求解结果。空间扩展中 σ=0.35 时编码/线性为 35.1827/35.8609，σ=0.5 时为 23.6964/10.4199。

以下脚本在项目目录用 `python -B -` 执行，直接读取逐行证据。

```python
from math import sqrt
import csv
for v in (128,188):
    u=v/255
    y=((u+.055)/1.055)**2.4
    l=116*y**(1/3)-16
    print(v,abs(y-.5),sqrt(((100-l)**2+l*l)/2))
rows=list(csv.DictReader(open("evidence/conditions.csv")))
lim=[r for r in rows if r["average"]=="linear" and r["match"]=="linear"]
print(len(rows),len(lim),max(abs(float(r["excess_rgb_mse"])) for r in lim))
print([(r["sigma"],r["method"],r["de76_rms"]) for r in csv.DictReader(open("evidence/scale_probe.csv")) if r["fixture"]=="neutral" and r["cell"]=="1" and r["sigma"] in [".35",".5","0.35","0.5"]])
```

## 适用范围

输入为程序生成的无透明度 8 位 sRGB 小图、相位边、固定色卡和确定种子的色样。四个注册判断各有可失败的量或构造反例；滤波排序反转属探索性结果。受试者、物理显示器、真实观看距离和自适应重采样均不在测量范围内，逐像素 ΔE76 仅表示所设代理损失。

