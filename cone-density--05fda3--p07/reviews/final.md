# P07 V3 独立复验 · 砂锥标定判断与留一复算

评审 /root/workflow_review 未参与候选设计或研发。冻结提交 `7e11db406b284c70119e561bed7213c7007acccc`，仅复制该提交的快照到 /tmp/05f-workflow-v3 执行。Linux x86-64，Python 3.12.14。初评见 P07.md。

**结论：原 CV 缺陷已关闭；新增最大影响来源仍需一项中等修正。** 以原评审的三次 200、1600、3000 kg/m³ 重跑，两个孔均为 review、CV 为 87.5%，未指定实验室限值时均附 sand_cv_no_limit。在新批次设 3% 限值时，孔标记 exceeded，并保留可复核的基准计算。已阅读 cone.py 的归档版本路径、逐次剔除与汇总。原 SD105 图 1、2 实际打开核对，工作单的湿/干密度依次为 145.2/133.5 和 119.2/98.4 lb/ft³，压实度为 100% 和 96%。公开应用数据为带已报告项目的重算。

**重开与反例。** 下列命令中旧档案由我用 V1 从公开输入独立生成，V3 读回 v1 摘要一致。新档案用 V3 从自造现场数据生成并重开，同一报告可重算；单改档案报告中的最大来源后，重开退出 2。16 项测试通过。

```sh
python -B cone.py audit /tmp/05f-review-workflow/variable-sand.json -o ../prev-cv.json
python -B cone.py reopen /tmp/05f-review-workflow/reaudit.json
python -B cone.py audit ../simple-symmetry.json -o ../simple-symmetry.audit.json
python -B cone.py reopen ../simple-symmetry.audit.json
python -B cone.py reopen ../changed-archive.json
```

**P07-F1，中等，待修后复验，责任人为 P07 实现者。** 在 examples/calibration-day.json 的首孔保留 kg 单位，soil 设为 {"net":1.87}，moisture.wet_gross 设 130 g，干总重 110 g、皮重 10 g 保留。删除第二孔，三次 vessel.after 改为 4.6、3.2、1.8 kg，before 均保留 5 kg，sand_cv_limit_pct=3。完整输入保存在评审目录 simple-symmetry.json。基准、剔除首次及剔除末次的砂密度为 1600、2300、900 kg/m³。分数算术独立结果的干密度分别为 4675/3、107525/48、14025/16，两次变化严格等于 +32725/48 与 −32725/48 kg/m³。实际 JSON 分别为 681.770833333333333333333333 和 −681.7708333333333333333333332。终端与 max_sources 只列 vessel[3]；应并列 vessel[1]、vessel[3]。原始输入为普通实验室精度，未依赖极大数或异常单位。

cone.py 的 hole_influence 在约 332–345 行对两条不同运算顺序得到的 Decimal 做精确相等比较，有限精度舍入改变了需要复查的称量编号。两次敏感度数值在工作精度内正确，基准孔与 CV 不受影响。建议以一致的精确算式或有明确数值误差界的并列判断列出全部来源，同时保持可区别的真实差异。复验采用此固定输入，检查 CLI 与归档均出现两个来源，并覆盖 v1/v2 重开。 [SDDOT SD105 工作单](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=182)
