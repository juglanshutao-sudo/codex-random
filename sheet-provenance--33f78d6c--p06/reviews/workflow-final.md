# P06 Sheet Provenance V3 独立终审

审查人 `/root/workflow_review`，未参与实现。以 `git archive a188229d4af770a1329812ee1674c1b56832888d` 导出项目，在 Linux、Python 3.12.14 下实测。**通过。W06-1 已关闭。**

使用旧版恰好会拒绝的 131,073 个字母的单字段来源，执行 `assemble → verify → export → restore → trace` 成功，恢复结果逐字节相等；记录追溯返回完整 131,073 字符。131,072 字符仍正常。文档现给出单字段上界与内存适用范围，本轮未尝试逼近内存极限。

对独立构造的中文 UTF-8 BOM 竖线表、Windows-1252 分号表和仅表头 TSV 重新建包，确认三份均可逐字节恢复后移除临时源件。执行 `python sheet_provenance.py trace bundle.zip 新表 2`，返回物理第 2–5 行、前导零值 00012、全角 ００４、主动排除的含 CRLF/CR/LF 备注、缺失统一字段 unused。下一条的已映射空串显示为值为空字符串。尝试查仅表头来源得到明确诊断。修改 ZIP 中另一来源的测量值后再查询正常来源，返回 `merged table digest mismatch`。以 V3 打开初审冻结版本产生的实际 V1 归档，也能追溯到未映射字段的原值 €。

随附 344 条观测的三个年表逐字节还原；重复写目标、损坏归档的拒绝行为继续成立。全部 10 项项目测试通过。复验命令为 `python -B /tmp/33f-workflow-final/check06.py`。原始输出为同目录 out06.txt、suite06.txt。
