# P08 Traverse Book 第一轮独立审查

版本 V1，提交 `0756f248850763f04b56b7e5257739d0738264eb`。签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。在该提交的临时 git archive 中读码、复算和修改报告副本。

**需求与实物。** 阅读 Trimble 的闭合、附合导线及 Compass/Bowditch 流程，核查项目文献使用说明、Willis 三边数据和 traverse.py 的方向、权重、导出、复核分支。工作底稿面向外业复核人员，机器读回必须能辨认计算表与摘要的损坏。[Trimble 测量手册](https://help.fieldsystems.trimble.com/trimble-access/latest/en/cogo-traverse.htm)

**用户操作。** `python3 -B traverse.py adjust examples/willis-control.json examples/willis.csv --out willis-report`，随后 `verify willis-report`，均返回 0。独立读取 legs.csv 和 summary.json，ST A 为 336571.12138780342、6245405.590543407 m；194.6739 m 总长、误差 0.020690 m，原始精度 1∶9409.278650049322，PASS。项目 8 项 unittest 通过。

**P2，摘要复核接受破坏 JSON 类型的编辑。** 将导出摘要的 zero_misclosure 从 false 改为 0，verify 仍返回 0，并声明逐边 CSV 与摘要重算一致。第二组独立控制为 A(0,0)→B(100,0)，唯一观测 90°、100 m，精度阈值 5000。将生成的 leg_count 从整数 1 改为布尔 true，verify 同样成功。代码直接比较 Python 字典，其中 false 与 0、true 与 1 被视为相等。依赖整数计数或布尔开关的归档程序会看到不同数据类型。

**闭环标准。** 验证摘要字段的 JSON 类型，错误指明字段并返回 2；正常 Willis 仍返回 0，超限原始质量继续可从报告读回。待新版独立复查。
