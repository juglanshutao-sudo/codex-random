# P13 Partner Witness 独立终版复验

签署者 /root/review_systems，未参与实现。被审冻结提交 39811e44dc954e7ccc48cf8281d9abb3eacd5d0b。由 git archive 解包，Linux、Python 3.12.14。

- 在 CLI 的 verify 中重开 V1 原始矛盾证书（rejected C–y 同时携带 matching），得到退出 2 和不合法状态字段诊断。按照更新后的 README 用 pair -- PROFILE -研修 --接收 能生成合法见证。
- 执行 python -B -m unittest discover -s tests -v，10 项通过；python -B oracle_sweep.py 在全部三个规模以下及所列大规模样本上的 422837 个逐对判定完成。自编 check13.py 再次穷举 4344 个双射，核对支持边集、正证书的实际分配、各方极值；删去最后一条极值提议后核验拒绝。
- 实际用 explain 导出 D–w 拒绝、C–x 支持和 C–y 拒绝的三份解释。D–w 文本与随附样本逐字节相同，并回查原表，第三次提议中，x 将 B 排第一、C 排第二；C 的四个选择分别是被拒、阻挡、保留、阻挡。C–x 的双方第三志愿与完整分配也一致。此次检查范围内原问题已关闭，新增文本可复现。
