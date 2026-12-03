# 独立审查记录

[V1 独立工作流报告](workflow-v1.md) 在冻结提交 e4393d45ccf0041974a847a1bb7a905ce2e54905 实跑 CLI，通过 80 个额外小例核对最优性，并发现院校名拼写失配无法察觉的问题。

V2 修正已在 [阶段记录](../STAGES.md) 附有前后对照。V3 支持以最近已公布版本为新的离线工作底表。作者自验完成，待独立终验。终验可直接运行以下入口，再自拟院校和连续缺席输入核对。

```sh
python3 panel.py samples/school-check.json
python3 panel.py samples/two-calls.json --absent 梁知 --next-input > published-1.json
python3 panel.py published-1.json --absent 许嘉 --notice
python3 panel.py published-1.json --absent 许嘉
python3 test_panel.py
```

V3 终验另外发现近 256 KiB 的合法输入导出的下一版底表无法重开。V4 的作者修正记录与上一轮记录分开保存：[大小边界与实际结果](../STAGES.md)。可运行 `python3 evidence/export_size.py` 复验三种边界。最终状态待独立评审确认。
