# P13 同成本偏差终验

独立工程评审 /root，受审提交 c7a2166059cb923950ca6099c47e547d1a29a765，Linux、CPython 3.12。用 git archive 解出项目单独运行。初审的 A/B 并列见证列于 [初审记录](lead.md)。

对 tie 执行 check-alternatives 后返回 verified alternative，展开主证书与第二条回放能区分缺失 A 和缺失 B，两条费用相同。对 sequence 的 missing 案例，穷尽证书含 7 个势函数状态，独立命令返回 verified exhausted。11 项测试通过，其中包括删减证明、自环及仅改变动作顺序的负例。费用和偏差仍受用户设定的移动代价、标签及精确终标识约束；预算耗尽只支持未知结论。初审问题已关闭，V3 终验通过。[完整命令与输出](final-output.txt)
