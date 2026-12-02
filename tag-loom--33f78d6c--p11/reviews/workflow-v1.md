# P11 Tag Loom 独立工作流审查

审查人 `/root/workflow_review`，未参与实现。以 git archive 导出冻结版本 `855d038343ad83ef7eba66d7ddee5e69d50933c5`，在 Linux 和 Python 3.12.14 运行真实 CLI。结论为暂缓全流程验收，一种可接受的人工复核会使下一版本无法训练。

## 使用及评估结果

独立编写屋顶漏水、照片重扫、保管期限、数字登记号、午餐五份收件。路由仅对保管期限建议了 disposition，其余四份弃答。重复导入后仍为五件。人工把漏水工单派往 facilities 并排除午餐便笺，重开数据库可以看到原判、复核者和理由，过期的 `--at 0` 被拒绝。将训练 JSONL 导入新库得到 110 条，审计导出保留全部五件。覆盖已有原库受到保护。项目原有四项测试通过。

另从新建库执行 `evaluate data/holdout.jsonl`，核对 109 条训练与 42 条测试的 ID、正文及条节组在两侧不重合。8 个留出条节中有 34 份得到了建议，其中 33 份符合其章节标签；强制首选命中 38/42，多数类基线为 15/42。留出材料与训练同源，段落标签来自上级法规条节。此测量支持同源段落分类复现，无法推断现场准确率或审核耗时。本人编写的五件仅作工作流测试。[语料的法规来源](https://www.govinfo.gov/app/collection/cfr/2024/) · [只读预测与人工标注流程参考](https://labelstud.io/guide/predictions.html)

## W11-1　确认数字工单后，导出的训练集会使整版训练中止（高）

以下命令在已训练的 desk.sqlite 上执行一次。输入自备 `id=job-4`、`group=case-4`、非空来源和正文 `123-456/2026` 的 JSONL。档案登记编号做正文时，人工可以凭原件作出决定。

```sh
python loom.py desk.sqlite route own.jsonl
python loom.py desk.sqlite review job-4 --at 0 --label disposition --actor LC --reason "Checked assigned paper case"
python loom.py desk.sqlite export training > learn2.jsonl
python loom.py broken.sqlite train learn2.jsonl
```

前三步成功，第四步退出 1 并报 `Tag Loom: job-4 has no usable training terms`。已签决定保留，未生成残缺新库，但同一导出中的其他可学习工单也无法用于再训练。关闭条件为已签决定可长期追溯，正常导出的训练文件可直接创建新库，且对没有模型特征的工单给出清晰的处理结果。复核前后的队列及排除项应有回归测试。

独立复验命令为 `python -B /tmp/33f-workflow-probe/check11.py`，原始控制台结果见同目录 out11.txt。
