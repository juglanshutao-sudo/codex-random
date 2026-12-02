# P14 · 独立终验

评审 /root/p13，未参与实现与修正。git archive 解出 `ab16593b3be57fdf4dc46e5ccae05d2497f9a47f`，在 Linux 与 Python 3.12 的独立临时目录复验。

- 在 desk/editor/press 三份示例的 9 个事件上运行 audit。81 个有序对包括 before 25、after 25、same 9、concurrent 22。进程内 monkeypatch 只将 after 判成 concurrent 后，audit 抛出 audit_failed，报告双方实际与预期关系。再独立把四种标签的每种替换成另三种，全部 12 个单类错标均被识别，复原函数后再次成功。关闭 V1 评审的问题。
- 逐进程选择 0–3 个事件前缀，共枚举 64 个切口。直接重读原始 JSONL，按原顺序和消息两端构建前驱闭包条件，计算已收未发和已发未收的实际消息集合。与每个 cut 的一致性、事件数、两个见证列表逐一比较，25 个一致、39 个不一致，全部一致。
- 用 CLI 分别执行 cut --through pitch --through coffee --through plates 和 cut --through proof，重开标准输出后与 evidence/snapshot.json、evidence/inconsistent-cut.json 对象相同。后者给出 ink→proof 的缺失发送见证；正常的快照分析在两种结果下均返回 0。执行 `python -B -m unittest discover -s tests -q`，9 项通过。

原独立核查的漏检已修正，完整前缀切口及消息见证通过，可按封闭、完整点对点日志的范围验收。
