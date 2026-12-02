# 配对凭证机独立产品评审

**通过。** 任务 `20261201-8c7d55fa-P15`，版本 1.0.0，提交 `e9556f5107fe6e1e42e80bc0852c9b7a3adf050f`，项目树 `b77596b40e5f40c25b1bd887813a2579e0a26054`。审查者 `/root/systems_review`，2026-12-02 UTC。以 `git diff <提交> --stat -- .` 核对项目无差异，从提交的项目树以 `git archive` 导出独立临时目录。环境为 Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

## 从用户入口复核

在导出目录执行以下命令。

```sh
bash demo.sh
python3 -B verify.py --explain examples/outage.json examples/outage.proof.json
python3 -B -m unittest discover -s tests -v
python3 -B audit.py --scipy
```

示例中实验室五项任务的成本与对偶下界均为 −10，备用台空闲。故障班次生成两任务共用一个工位的缺额，已存证书也通过。Google 算例复现四条公开匹配，成本 70、55、95、45，合计 265。畸形矩阵、篡改成本均退出 2。15 项单元测试通过，审计执行 21,234 个穷举图、1,200 个随机及行平移实例、120 个 SciPy 对照，对照中 67 个最优、53 个不可行。

## 独立矩阵及伪证

我另构造以下 4×6 矩阵。行名 T0–T3、列名 R0–R5，点号在 JSON 中写为 null。对每组执行 `python3 -B solve.py -`；另建目录仅复制 verify.py，以 `python3 -I -S -B verify.py /绝对路径/实例.json -` 读取证书。独立用 `itertools.permutations(range(6),4)` 列出 360 种候选，过滤缺边后求最低成本。

```
A = [[-9,2,.,.,.,.],[-8,.,.,.,.,.],[.,-5,-6,.,.,.],[.,.,.,2,-3,.]]
B = [[0,1,.,.,.,.],[2,.,.,.,.,.],[.,-1,.,.,.,.],[.,.,0,2,.,.]]
```

A 只有 2 种合法完整指派。求解器给 R1、R0、R2、R4，成本 −15；独立验算输出 primal_cost=dual_bound=−15，与枚举最小值相同。分别将成本加 1、把闲置 R5 的列势从零改成 −1、把实例摘要改成 64 个零，验算均退出 2，依次指出声明成本、原对偶目标、实例摘要错误。B 零种合法完整指派。证书显示 T0/T1/T2 共用 R0/R1，缺额 1，验算通过。删掉 R1，以及只保留 T0 但保留两个邻居，两次均退出 2，分别检出邻域不全与无严格缺额。

## 来源和结论边界

已对照 Google 原表全部 16 个数及最优解；官方页面与仓内 JSON 一致。SciPy 手册允许高矩阵只指派部分行，审计代码明确要求覆盖所有任务后才算可行。[Google OR-Tools 算例](https://developers.google.com/optimization/assignment/linear_assignment) · [SciPy 手册](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html)

查看求解器更新树外松弛量及翻转路径，查看独立验算器重算可行边、非正列势、原对偶等值和 Hall 完整邻域。数学条件与来源对应。[势与紧边](https://cp-algorithms.com/graph/hungarian-algorithm.html) · [Hall 定理 16.3.3](https://opentext.uleth.ca/Combinatorics/sect_Latin-squares-SDR.html)

本轮实际覆盖一次性单容量整数指派；实验室班次是作者创作，第三方参照是公开教学算例，额外矩阵由评审构造。评审结果支持已登记的命令行交付与独立验证功能。无阻断项。
