# P13 查询输入复验

评审提交 `b7d779790b118b50beab822523a7c780d172338c`，从新目录重新执行 CLI。原报告中的输入诊断已关闭。

- 原例 Writer、方法 Writer.write 在 inspect 和 diff 均退出 2，标准错误明确提示 method 必须为单个标识符。空方法名及目标 Bad.Name 同样返回 2。
- 合法未声明方法 unregistered 仍成功返回 0 和空 owner。合法类名 Absent 配原图返回 1、unknown-class。正常 diff 仍从 Audit 改到 Compress。
- 完整 16 项测试、CPython 10,400 图和 282 个 Perl 样本再次通过，数量与初评一致。
