# P11 Tag Loom V3 独立终审

审查人 `/root/workflow_review`，未参与实现。以 `git archive a92f677152004b125a44805e28eaf96197947233` 导出项目，在 Linux、Python 3.12.14 下实测。**通过。W11-1 已关闭。**

对含数字正文 `123-456/2026` 的工单执行 `route → review --label disposition → export training → train`。新库的建库回执为 111 条归档、110 条参与训练、`audit_only_ids=["job-4"]`。从新库再次导出，标签、全文、初始预测、复核人和理由仍可追溯。直接打开初审留下的旧版 SQLite，查询原工单得到 `training_use=audit_only_no_terms`，查询前后数据库散列相等。将初审时使全批次训练失败的原始 JSONL 交给 V3，可直接创建新库。

另用自编四条带标签材料运行 `diagnose --margins 0 100`。组 A、B 各核算一次，留出 C 会让 storage 类失去全部可学记录，报告明确列出 C 及原因。纯数字第 3 号单独列为仅归档。对 110 条可学记录的已纠正库对比 0、1、4、1000 四个门槛，建议数分别为 102、85、50、0，错派数为 10、4、0、0。诊断前后 SQLite 散列不变。实际执行新旧两版的示例回访，probe-copy 从弃答（分差 0.361441）变为 digitization（2.269878）。

重复收件安全，旧版复核号被拒绝。独立留出评估保持 8 个条节、42 条材料、34 条建议中 33 条符合章节标签，强制首选 38/42。训练分组诊断与同源法规留出都无法直接推算现场工单准确率。全部 7 项项目回归测试通过。复验命令为 `python -B /tmp/33f-workflow-final/check11.py`，原始输出为同目录 out11.txt、suite11.txt。
