# V0 实验

2026-12-02，从 Zenodo 完整的 ListRecords 响应抽取不透明令牌，与含保留字符、空格和 Unicode 的自制令牌分别 URL 编码后反解。运行 `python3 evidence/v0/probe.py /path/to/page.xml`。结果见 result.json。首批的 cursor 为 0、估计总量为 9143160，收到 50 条时仍有非空令牌，因此不能证明覆盖。V1 将请求身份、链终结和覆盖提交拆成可检查的步骤。
