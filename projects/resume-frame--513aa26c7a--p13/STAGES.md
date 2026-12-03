# 阶段记录

## V0 · 最小语义见证

目标是先确定跨内层转发的恢复边界。实现显式机器与两个手算 JSON 程序。执行 `PYTHONDONTWRITEBYTECODE=1 python3 v0_probe.py`，两个断言均通过，依次输出 8（21 步）及 107（32 步）。逐事件输出保存在 `evidence/v0/run.jsonl`。当时机器摘要为 `03f6755718e7f4e13bda43bb166e673e31c8ecd6de61b3befc335d7e5ad3f22b`。使用 `sha256sum -c evidence/v0/SHA256SUMS` 可验证原始文件。此阶段还缺少独立基线、输入检查和命令行回放。

## V1 · 可审冻结

增加 JSON 文法验证、程序运行与人读事件列表、成功和失败执行归档及回放、直接语义参考实现、恢复/中止/复用三个示例，以及逐个验证的有限实验。运行 `python3 verify.py --rows /tmp/resume-frame-cases.jsonl` 通过 7 组检查，2,028 次逐例比较零差异。运行 `python3 resume_frame.py replay evidence/v1/forward.run.json` 可重开 8 事件、32 步的记录。版本内容与原始记录用 `sha256sum -c evidence/v1/SHA256SUMS` 核验。尚待独立审查，有界对照没有覆盖所有结构或机器步数上限以上的程序。

## V2 · 源程序和上次归档的完整性

依据 [独立评审](reviews/independent-v1.md) 对 V1 重跑硬链接案例，并增加真实文件大小配额所致的部分写入。旧版允许硬链接覆盖源文件；64 字节配额使原有归档截断，重放退出 2。两种现象均记录于 [修复前探针](evidence/v2/before.json)。改为按设备和 inode 检查别名，单独文件中完成序列化、flush 与 fsync 后再用同目录原子替换。错误路径清理临时文件。运行 `python3 -B verify_export.py` 后，三类别名全部被拒且源字节未变，独立导出可重放；注入部分写失败后原归档字节未变、重放退出 0，临时文件残留数为 0。见 [修复后输出](evidence/v2/after.json) 和 [7 组回归及 2,028 例对照](evidence/v2/regression.txt)。V2 清单针对该阶段文件；V1 清单绑定当时冻结版本。掉电持久性未测试。
