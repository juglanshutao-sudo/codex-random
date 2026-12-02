# P06 Sheet Provenance 独立工作流审查

审查人 `/root/workflow_review`，未参与实现。冻结提交 `2500e5f3817b4f36f75f4327e4429e25751711f2`，以 git archive 导出项目，使用 Linux、Python 3.12.14 在独立目录运行。结论为可交接和恢复实测通过，有一处未公开的合法字段长度上限。

## 使用结果

按科研观测队伍的交接流程执行 `assemble config.json bundle.zip`、`verify bundle.zip`、`export bundle.zip table.csv` 和逐源 `restore bundle.zip ID recovered`。自制三份输入为 UTF-8 BOM 的中文竖线表、Windows-1252 分号表、仅表头的 Latin-1 TSV。第一文件的一个引号字段同时含 CRLF、CR、LF，两个数据行分别标为原文件 2–5、6–6 行。统一表保留 `00012`、全角 `００４`、`München` 和含小数逗号的 `01,1`。三份恢复文件均与输入逐字节一致，包括未映射列、BOM、手工引号与缺失的末行换行。再次导出到已有 CSV 返回 2；替换 ZIP 内测量值后 restore 返回 2 并报 `merged table digest mismatch`，未创建目标。

再次核对随附研究包，344 条实际观测的三个年表都可逐字节还原。项目原有七项测试通过。来源列和重建原件的价值与 csvstack 的实际合并功能、CSVW 的来源记录约定相符。真实样本是另行拆分和重排的研究数据，未开展研究组交接访谈。[csvstack](https://csvkit.readthedocs.io/en/latest/scripts/csvstack.html) · [CSVW](https://www.w3.org/TR/tabular-data-model/#simple-example)

## W06-1　单字段 131,073 字符即失败（中）

配置设一个来源、一个映射字段 `notes → v`，用 UTF-8 生成 `notes\n` 后接 131,073 个 ASCII 字母，整个文件仅约 128 KiB。运行 `python sheet_provenance.py assemble long.json reject.zip`，退出 2，报 `long: record 2, line 2: field larger than field limit (131072)`。缩短一字符正常建包。此上限会影响带长文本备注的研究表，说明书只给出内存边界。关闭条件为对该字段完成建包、统一导出与字节恢复，或明确并主动执行有理由的字段长度上限，在验收中覆盖上限两侧。输出安全性已满足。

复现命令为 `python -B /tmp/33f-workflow-probe/check06.py`，脚本生成全部独立试件。操作及错误原文见同目录 out06.txt。
