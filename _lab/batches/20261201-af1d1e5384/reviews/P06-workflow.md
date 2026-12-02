# Night Submission · 官方样例与提交边界

评审 /root，未参与产品实现。冻结 070843e1a5fbdd76c6b66919d8330700060b23f5，Python 3.12.14，Linux。通过 git archive 单独运行。读取 AAVSO v1.2 网页中 “2. A little more information” 完整示例，保存其 4 行 SS CYG 标准测光与表头，运行 python night_submission.py --json input.txt。4 次检测均通过，零警告，与示例一致。

将最后一行滤镜 I 改为 O，NOTES 改为 custom filter。仍有 4 行通过、零警告。v1.2 将 O 列为一种代码，并在同一条说明中指出 WebObs 无法使用该选择。离线工具可以接受格式，但应向准备上传的用户提示文档记载的兼容限制，勿宣称实时端点状态。负责人 P06。复验应区分合法且有说明的 O、缺说明的 O 和普通滤镜，核对 --warnings-as-errors、物理行和严重性。[AAVSO 格式说明](https://archive.aavso.org/aavso-extended-file-format/)
