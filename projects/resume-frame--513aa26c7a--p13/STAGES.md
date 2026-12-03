# 阶段记录

## V0 · 最小语义见证

目标是先确定跨内层转发的恢复边界。实现显式机器与两个手算 JSON 程序。执行 `PYTHONDONTWRITEBYTECODE=1 python3 v0_probe.py`，两个断言均通过，依次输出 8（21 步）及 107（32 步）。逐事件输出保存在 `evidence/v0/run.jsonl`。当时机器摘要为 `03f6755718e7f4e13bda43bb166e673e31c8ecd6de61b3befc335d7e5ad3f22b`。使用 `sha256sum -c evidence/v0/SHA256SUMS` 可验证原始文件。此阶段还缺少独立基线、输入检查和命令行回放。

## V1 · 可审冻结

增加 JSON 文法验证、程序运行与人读事件列表、成功和失败执行归档及回放、直接语义参考实现、恢复/中止/复用三个示例，以及逐个验证的有限实验。运行 `python3 verify.py --rows /tmp/resume-frame-cases.jsonl` 通过 7 组检查，2,028 次逐例比较零差异。运行 `python3 resume_frame.py replay evidence/v1/forward.run.json` 可重开 8 事件、32 步的记录。版本内容与原始记录用 `sha256sum -c evidence/v1/SHA256SUMS` 核验。尚待独立审查，有界对照没有覆盖所有结构或机器步数上限以上的程序。

## V2 · 源程序和上次归档的完整性

依据 [独立评审](reviews/independent-v1.md) 对 V1 重跑硬链接案例，并增加真实文件大小配额所致的部分写入。旧版允许硬链接覆盖源文件；64 字节配额使原有归档截断，重放退出 2。两种现象均记录于 [修复前探针](evidence/v2/before.json)。改为按设备和 inode 检查别名，单独文件中完成序列化、flush 与 fsync 后再用同目录原子替换。错误路径清理临时文件。运行 `python3 -B verify_export.py` 后，三类别名全部被拒且源字节未变，独立导出可重放；注入部分写失败后原归档字节未变、重放退出 0，临时文件残留数为 0。见 [修复后输出](evidence/v2/after.json) 和 [7 组回归及 2,028 例对照](evidence/v2/regression.txt)。V2 清单针对该阶段文件；V1 清单绑定当时冻结版本。掉电持久性未测试。

## V3 · 在事件边界检查一次恢复的去向

目标是解释嵌套错误恢复中谁接走外送操作，以及发起的恢复是否真的把值交回。新增 `inspect`，复用归档校验后单次扫描事件前缀，按句柄关联捕获、恢复与返回，展示按查找顺序的处理器和源位置。已有归档格式及求值转移保持兼容。导入场景中，继续策略因内外两次恢复得到 16，中止策略得 422 且使已经恢复的内层调用失去返回路径。结构相同的输入与独立参考语义均有验证。使用 `--at 2 --handle 1` 可看到早期状态仍为 resumed；针对第 2 个事件查询尚未创建的 k2 会退出 2。步数上限、未处理效应、V1 旧归档、篡改帧次序均有专门检查。

`python3 -B verify_inspect.py` 通过 4 组检查。原验证和导出故障测试重跑通过。见 [新增检查原始输出](evidence/v3/inspect-tests.txt)、[原语义回归](evidence/v3/regression.txt)、[导出探针](evidence/v3/export.json) 及两种策略的可重放 JSON。当前模式定位效应事件和恢复调用，普通加法与绑定的单步局部变量不在归档中。独立复验待办。
