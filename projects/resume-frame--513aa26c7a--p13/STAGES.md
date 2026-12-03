# 阶段记录

## V0 · 最小语义见证

目标是先确定跨内层转发的恢复边界。实现显式机器与两个手算 JSON 程序。执行 `PYTHONDONTWRITEBYTECODE=1 python3 v0_probe.py`，两个断言均通过，依次输出 8（21 步）及 107（32 步）。逐事件输出保存在 `evidence/v0/run.jsonl`。当时机器摘要为 `03f6755718e7f4e13bda43bb166e673e31c8ecd6de61b3befc335d7e5ad3f22b`。使用 `sha256sum -c evidence/v0/SHA256SUMS` 可验证原始文件。此阶段还缺少独立基线、输入检查和命令行回放。

## V1 · 可审冻结

增加 JSON 文法验证、程序运行与人读事件列表、成功和失败执行归档及回放、直接语义参考实现、恢复/中止/复用三个示例，以及逐个验证的有限实验。运行 `python3 verify.py --rows /tmp/resume-frame-cases.jsonl` 通过 7 组检查，2,028 次逐例比较零差异。运行 `python3 resume_frame.py replay evidence/v1/forward.run.json` 可重开 8 事件、32 步的记录。版本内容与原始记录用 `sha256sum -c evidence/v1/SHA256SUMS` 核验。尚待独立审查，有界对照没有覆盖所有结构或机器步数上限以上的程序。
