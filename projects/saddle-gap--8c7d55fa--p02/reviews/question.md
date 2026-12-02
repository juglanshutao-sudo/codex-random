# P02 研究问题、文献、假设与可证伪性独立评审

**裁决：通过本项评审。** 任务 `20261201-8c7d55fa-P02`，项目版本 `1.0-review`，审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。独立审查者 `/root/research_question`，2026-12-02 UTC。

## 预注册与运行环境

`git merge-base --is-ancestor 6bcfb106d8a3013bfbf3a4cc79de37940edc3e37 651835e631111b36228ecdf9d647b9a7a0a34d45` 返回 0。`git ls-tree -r` 显示 12 月 1 日 18:20:08 UTC 的注册提交在该项目目录仅含 preregistration.md，注册稿及评审稿中的对象均为 `8075c251729f0754a9ab6dc13c3a7243aa59bf9f`。审查时以冻结 Git 树列出的每个已跟踪文件的 blob ID 逐项重算二进制内容摘要并复制至临时目录，所有摘要相符。运行目录为独立副本 `/tmp/cedar-question-9apbMn/projects/saddle-gap--8c7d55fa--p02`。Linux 6.18.64 x86_64，CPython 3.12.14、mpmath 1.3.0。

## 问题与文献

Carvalhaes 与 Suppes 的第 II、III 节将静止释放周期联系到完全椭圆积分与 AGM。Shampine 与 Thompson 讨论用连续近似的零定位估计事件时刻，此处只取首次平滑横截过底。Goldberg 的 ulp 讨论适用于“速度变化、位置舍入回原值”的机制，但没有替本实验给出某个具体步长的阈值。相同 RK4、相同过底读数和按实际余角匹配的第三组使机制可区分。[AGM 原文](https://suppescorpusd9.sites.stanford.edu/sites/g/files/sbiybj25506/files/media/file/approximations_for_the_period_of_the_simple_pendulum_based_on_the_arithmetic-geometric_mean_431.pdf) · [事件定位原文](https://www.sciencedirect.com/science/article/pii/S0898122100000456) · [Goldberg](https://docs.oracle.com/cd/E19059-01/stud.10/819-0499/ncg_goldberg.html)

## 可证伪检验和实际读数

运行 `python -B saddle.py case`，主测点给出 T=137.26253137439、常规角/Hermite 相对误差 0.096371、余角/Hermite 1.8793×10⁻¹²。常规角记录 1408 个停步，余角记录 0 个。匹配常规坐标实际起点的余角法得到 T≈137.130140077，暴露初值量化的影响。运行 `python -B saddle.py case --gap 0.1 --step 0.03125`，两种坐标的 Hermite 周期同为 17.538233820（显示精度内），误差约 6.05×10⁻⁹。这一对照排除了“任意释放条件都有数量级改善”的解释。

从原始 sweep.csv 中提取同一组读数，使用 90 位 `ellipk` 的参数形式独立计算周期。目标 T=137.262531374385902，常规角误差 0.096371142062、余角误差 1.8792778105×10⁻¹²，两项判据（≤10⁻⁷ 和比值≥100）均满足。高精度参考与作者 binary64 AGM 的末位差异不会改变裁决。

以下脚本在项目目录用 `python -B -` 执行，直接读取逐行证据。

```python
from mpmath import mp
import csv
mp.dps=90
for r in csv.DictReader(open("evidence/sweep.csv")):
    if r["event"]!="hermite" or r["chart"]=="gap_matched": continue
    d,h=map(float,[r["gap_rad"],r["step"]])
    if (d,h) not in [(1e-14,1/256),(.1,1/32)]: continue
    t=4*mp.ellipk(mp.cos(mp.mpf(d)/2)**2); err=abs(mp.mpf(float(r["estimated_period"]))/t-1)
    print(r["gap_rad"],r["chart"],mp.nstr(t,19),mp.nstr(err,11),r["stalled_steps"])
```

## 适用范围

输入是无量纲、无阻尼、无驱动、定长、零初速度摆的确定性合成网格，使用近顶部的正余角作为已知输入。三条越过截止时间的轨迹保留为删失。余角相对 π 非常接近时另一方向的消减，和真实读入的角度无法恢复余角，均界定其外推范围。单点比值只描述注册的坐标、步长、事件和本机数学库。

