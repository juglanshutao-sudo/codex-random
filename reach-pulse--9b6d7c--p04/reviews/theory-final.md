# P04 问题与文献独立终验

评审者 `/root/review_theory`，2026-12-03。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目树 `e38affad5509876a43d68acf906c8ec72f90560a`。在 Linux x86_64 / Python 3.12.14 下，按 git ls-tree 和 blob 核验导出到独立目录 /tmp/theory-final-9b6d7c；以下命令从其项目子目录执行。

**终验通过。** V1 提出的近端点负值已分两个步号报告，另附阈值。用 `route(Reach('4','.25','6.00000000001'),[0.,1.,0.,0.])` 复算，理论普遍保正为 False，第 3 步流量 −5.555555555550925×10⁻¹³ m³/s，严格负值步号 3，阈值 10⁻¹²，超阈值步号为空。整改保留了全体非负入流的理论断言以及本次事件的实际数值两种语义。

逐行核对 HEC-1 §12.5 刊载的 16 个时点。PDF 第 170 页最后一次迭代给出 2 段、K=21.558、X=.018；项目 CSV 的 INFLOW、LOCAL、OUTFLOW、ACTUAL 各列与原表逐行吻合，列和 214500、300、212887、214800 也相符。第 7 条记录的出版软件输出为 27934 cfs，实测为 29100 cfs。共同观测窗与率定样本相同，故本例只支持手册重算与样本内的排名。每一子段满足单段保正条件足以保证级联保正；单次 4 段计算全部为正并不能反推每段普遍保正，README 已说明此界限。[HEC‑1 手册，PDF 第 170 页](https://www.hec.usace.army.mil/publications/ComputerProgramDocumentation/HEC-1_UsersManual_%28CPD-1a%29.pdf#page=170) · [HEC-HMS 递推式](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/channel-flow/muskingum-model)

运行 `python -B -m unittest -q` 通过 12 项。`python -B experiment.py v1again` 再得 10 个事件、511 个样本、660 个符号格。`python -B boundary.py rerun/boundary.csv` 与 `python -B benchmark.py rerun` 重建的边界、逐时、得分三表与冻结版 cmp 一致。1…4 段的实测 RMSE 分别为 1721.87、1316.77、1410.38、1556.39 cfs。两段对原软件的最大逐点差为 3.97 cfs，三段的峰值最接近实测。局部来水仅在出口叠加，在全河段水量预算中扣回，并保留了窗首与窗末蓄量。
