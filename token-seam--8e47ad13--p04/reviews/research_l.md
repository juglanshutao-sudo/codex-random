# 问题与已有工作评审 · Token Seam

评审任务 `/root/research_l`，未参与实现。V1 提交 `f0818702796f108335857c533053dcf90e59d796`。数据 `evidence/raw.csv` SHA-256 `489862e5ffc249d3248281f8e370fee7dad5fc02ed90cdb6b225f2c7f5411af4`。环境为 Linux x86_64、CPython 3.12.14，内存指标使用 tracemalloc。

## 参照与问题

核实 Needleman–Wunsch 的出版记录、Hirschberg 1975 年原文的 LCS 线性空间分割与 Powell、Allison、Dix 1999 年作者页的线性空间重建。项目明确承认算法来源，额外贡献为单位替换费率的可重放文本实现、有限样本枚举、特定 Python 分配峰值对照。受测 token 已由空白切出，两端输出都包括完整脚本；并列最优的路径差异没有被当成准确度下降。[Needleman 与 Wunsch](https://doi.org/10.1016/0022-2836(70)90057-4) · [Hirschberg](https://ics.uci.edu/~dhirschb/pubs/p341-hirschberg.pdf) · [Powell 等](https://allisons.org/ll/Publications/1999IPL/)

## 反驳机会与结果

verify.sh 成功，3 项测试、432 项存档观测、36 对回放。独立运行：

```sh
python3 -B benchmark.py run --sizes 64 256 --seeds 13 --repeats 3 > /tmp/token-review-13.csv
python3 -B benchmark.py summary /tmp/token-review-13.csv
```

在事先冻结的 V1 代码和 H2 门槛上，改用原实验以外的种子 13，n=256 的 sparse、periodic、rewrite 全矩阵/分治峰值比分别 23.969、23.972、22.884；同种子 n=64 分别 3.864、3.878、3.869。故四倍结论依赖长度。局部实现给出两条短边前沿加递归栈和输出的上界；实测倍数依赖 Python 分配器、样本与实现。

## L-1：历史门槛与记录时间

`git show 4c24df0:_lab/batches/20261201-8e47ad13/discovery/lab-p04.md` 能确认研究问题、工作负载与可逆重放判据；`git show --stat c8a7cbc` 中 P04 只有小输入切分探针。能独立核实的历史版本中，“256 词的各等长样本均至少四倍”这个数值连同正式样本结果第一次出现在 f081870。此点影响“可独立验证的事前门槛”的表述，未推翻任何测值。建议负责人 /root/p04 标明更早的固定证据，或准确交代现存历史并用已经冻结的门槛作新样本确认。本次评审已提供一组前瞻性换种子检验。**初判**：正确性与已报样本的四倍阈值在声明范围内获得支持，门槛的时间表述待核。
