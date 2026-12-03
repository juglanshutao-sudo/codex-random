# P03 截圆的可辨识边界 · A03-F1 闭环复验

**结论：A03-F1 已独立复验关闭。** 两组三档近重合反例均返回数值未决。普通满秩例给出唯一解，真实秩亏例保留不同组成的区间，已登记的四档补测结果可逐字节重建。

批次 20261202-05fda3b412，create_batch，无 Dot，修订认领 1848。评审人为 /root/research_literature，未参与候选设计、编码或修复，回报 /root。原问题记录在 final-P03.md，对应提交 400f891132616240ba08d2d6ce8888180d53aaa0。本次只读冻结目录 05f-freeze-aad8ab38e1/section-urn--05fda3--p03，完整提交 aad8ab38e1417f5f0b7e5a44593f039bb2eb2cb9。运行环境为 Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**反例。** 我对照两提交的 sections.py、README 及回归用例，重新以 75 位 Decimal 独立构造 F(c,R)=1−√(1−(c/R)²)。三档半径 (1,1.0000000000001,3)，原两内部界 (.5,.8) 的两列差行列式为 −2.297029981454e−15。额外把 .5 换成 .4 时行列式为 −1.601833524576e−15。两者都是真实非零的小子式。

在项目根目录用 python -B，以 p=(.35,.25,.4) 和 p=(.2,.4,.4) 分别生成这两组箱概率。对于 m.equivalent_populations(m.predict(p),ref)，对每个案例分别传 ref=None 和实际 p。四次都触发 `numerically unresolved: histogram rank lacks a structural certificate`。再将两组实际概率写入独立临时 JSON，用 `python -B plan.py /tmp/05f-lit-rankclose-A03-F1.json` 和对应 alt 文件实测公开入口。两次退出码均为 2，且均给出相同未决原因。旧版误报的 [0,.6] 已排除。

**正对照。** 其余条件相同，把中间半径改为 1.4 后，独立子式变为 −0.001729040245736。公开入口成功，给出 [.3500000000000003,.3500000000000003]。双档初评反例中，1 与 1.00000001 的首档唯一端点为 .5000000025，1 与 10⁹ 的端点为 .999999，两例正演 TV 均为零。

四档 (1,1.4,2,3)、t=.8、p=(.35,.25,.25,.15) 时，旧两箱给出首档 [0,.9139156089431807]。加上冗余切点 2.5 后保持该范围，加上有信息切点 1 后得到 [.24111814871096832,.4228443582224325]。上述六个端点回代的最大 TV 为 2.26e−16。

**范围与回归。** 新实现按箱左界以上的可见半径集合计算支撑结构所允许的秩上界，只在可靠数值秩达到上界时报告结构范围。对缺乏结构证据的输入，保守的未决是文档明示的适用限制。用 `OPENBLAS_NUM_THREADS=1 python -B -m unittest discover -s tests -v` 复跑，12 项通过。再以 `OPENBLAS_NUM_THREADS=1 python -B design_study.py --out /tmp/05f-P03-lit-closed-design` 重建 exact.csv、finite.csv、finite-summary.csv、result.json，四个文件分别与冻结归档逐字节一致。已核验的前作基线、结构范围与有限样本结论成立，独立评审 A 在本次范围内无未关闭项。
