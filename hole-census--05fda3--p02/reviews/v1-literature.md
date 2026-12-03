# P02 孔数反推 · 独立研究评审 A

批次 20261202-05fda3b412，类型 create_batch，无 Dot，回报 /root。评审人为 /root/research_literature，未参加候选设计或项目研发。初评冻结提交 ab7789a1f28111e1e0def91bc3c8317ae03723af，目录为 05f-freeze-ab7789a1f2/hole-census--05fda3--p02。Linux 6.18.64 x86_64，CPython 3.12.14。

**判定。** 在单分量、边界分离、没有孔中岛的整格多边形上，面积、边界及严格内部三数恢复孔数的结论成立。坐标入口执行验证；仅输入计数的入口会接受可以直接判为矛盾的数据。此问题在独立初评中待改。

**查阅与来源。** 我读了 DESIGN.md、README.md、census.py、实验及原始 observations.csv，并查看文献。Beck–Robins 对格点多边形计数给基础，Ahn–Douglas 定理 6.1 直接给出带孔公式，Dubeau–Labbé 用欧拉特征讨论边界约定。将公式移项是已知结果。项目增量是独立测量三个量、可验证的作用域和同计数异形见证。常零基线正好检验误用无孔假设的后果，28 行是 7 个相关形状的变换，不能当成识别率推广。同仓 winding-census--4e0021--p04 研究自交及相反绕向对填充面积的影响，area-origin--ece7--p02 研究鞋带数值误差；已用 git show 对照冻结提交的 README。[Beck–Robins](https://www.math.kth.se/math/GRU/2012.2013/SF2742/texter/BeckRobinsBook.pdf) · [Ahn–Douglas](https://math.mit.edu/research/highschool/primes/circle/documents/2025/Hannah-Carolena-Final.pdf) · [Dubeau–Labbé](https://www.m-hikari.com/ijcms-password2007/17-20-2007/dubeauIJCMS17-20-2007.pdf)

**独立运行。**

```sh
python -B experiment.py > /tmp/05f-review-A-lit-obs.csv
sha256sum docs/evidence/observations.csv /tmp/05f-review-A-lit-obs.csv
python -B census.py counts 32 32 16
python -B census.py counts 36 40 17
python -B census.py shape examples/split-material.json
python -B census.py counts 5/2 3 0
```

两份观测表散列均为 350ba31acc5d32ad9c27c85fdd432c44cfc74a103e4aa39b42cd24fe97a3c1fa。h=0、1、2 三层分别 12、12、4 行全中，常零基线命中 12、0、0。八个非法轮廓被拒绝。第一条合法方孔读数推得 1；分离材料的三个数单独输入推得条件孔数 0，输入相应形状则退出码 2，提示有两个外环。这是同一公式只确定欧拉特征的实测例。

**发现 A02-1，责任 P02 负责人，待复验。** census.py 的 infer 第 103–108 行只查 h 非负且为整数。最后一条命令以 0 退出，输出 conditional_holes=2。每条格点简单环至少有 3 个不同边界顶点，h 个孔加外环必须满足 B≥3(h+1)。上述输入 B=3，所以形状不可能存在。在条件输出时也能用现有数字检出这一矛盾。建议添加该必要条件，保留合法的无孔及有孔对照，并继续声明计数检查不能证明存在相应几何。修正后应复跑上述命令。
