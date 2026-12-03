# P02 独立终验 A · 孔数反推

批次 20261202-05fda3b412，create_batch，无 Dot。评审人为 /root/research_literature，未参与候选设计或研发，回报 /root。初评提交 ab7789a1f28111e1e0def91bc3c8317ae03723af；本次只读冻结提交 400f891132616240ba08d2d6ce8888180d53aaa0 的 hole-census--05fda3--p02。Linux x86_64，CPython 3.12.14。

**判定：支持，A02-1 已复验关闭。** 我读了修订 README、census.py 的 infer、witnesses.py 和实际见证。每个环至少三枚独立边界点的必要条件已执行，且文档明确计数仍仅代表条件性推断。研究贡献限小型准确整格几何的交叉测量与构造见证。[带孔 Pick 公式定理 6.1](https://math.mit.edu/research/highschool/primes/circle/documents/2025/Hannah-Carolena-Final.pdf) · [一般欧拉特征](https://www.m-hikari.com/ijcms-password2007/17-20-2007/dubeauIJCMS17-20-2007.pdf)

**原问题复验。** 以 `python -B census.py counts` 分别测试 5/2 3 0、1/2 3 0、32 32 16、36 40 17。第一组由原先成功返回两孔改为退出 2，报告 3 个环至少需 9 枚边界点。第二、三组合法读数分别返回 0 和 1 孔。最后一组仍返回条件孔数 0，并标明几何未经核验，保持了分量歧义。

**新增机制实测。** `python -B witnesses.py --area 32 --boundary 32` 命中 7 个候选，返回两份见证。其一为从 6×10 矩形切去 4×7 角的 L 形，面积 32、边界 32、内部 17、零孔；其二为 5×7 框扣 1×3 孔，面积及边界仍为 32，内部 16、一孔。追加 `--interior 16` 后命中 5 图，孔数只余 1。留存的都是可读的完整坐标，文档限定有限图样族。

**主实验回归。** `python -B experiment.py > /tmp/05f-lit-final-obs.csv` 重建 28/28 个恢复值，零孔基线 12/28，八项非法输入均被拒绝；同归档表的 SHA-256 均为 350ba31acc5d32ad9c27c85fdd432c44cfc74a103e4aa39b42cd24fe97a3c1fa。逆推仍以一个分量为前提，范围内没有待修的 A 项。
