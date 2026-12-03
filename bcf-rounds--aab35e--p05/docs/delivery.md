# BIM 两轮协调议程 · 交付与复验

对照两个 BCF 导出的议题、评论和附件变化，按议程行回查原包中的成员与哈希。

生成两份官方历史归档的变更议程，再按 README 的 trace 命令回查 C2。

[演示或可用原件](../examples/buildingSMART/SOURCES.md) · [验证材料](../examples/buildingSMART/assignment-after.bcf) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
python3 -m bcf_rounds examples/buildingSMART/assignment-before.bcf examples/buildingSMART/assignment-after.bcf --out meeting
```

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

实测包括 buildingSMART 标准样例的两个历史版本。现场连续协调会议的文件未纳入验证。

[实用软件终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-practical.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/practical-v1.md)。

## 立项依据

BIMcollab 记录了参与者在离线编辑、归档和导入之间传递 BCF 的工作过程。 [需求来源](https://helpcenter.bimcollab.com/en/articles/342153-offline-workflow-bcf-manager)

[BIMcollab Reports](https://helpcenter.bimcollab.com/en/articles/351148-use-reports-to-create-a-backup-of-your-issues) · [IfcOpenShell BCF](https://docs.ifcopenshell.org/bcf.html) · [FME BCF Reader/Writer](https://docs.safe.com/fme/2023.1/html/FME-Form-Documentation/FME-ReadersWriters/bcf/bcf.htm)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
