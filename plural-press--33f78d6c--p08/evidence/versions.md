# 迭代记录

## V0 · 参数位映射

目标是检验最容易出错的假设。动态宽度和精度占用调用参数，但它们在占位符中写在值的前面。实现 `signature()`，让 `%*.*f %% %s` 和 `%4$s %3$*1$.*2$f` 产生相同的四项映射。接受这组重排、拒绝混用顺序/编号以及类型冲突为探针成功条件。实际运行得到两个相同的映射，三个独立反例都报错并附具体偏移量。此时只处理字符串，尚不能读取 PO。[V0 结果](v0.txt)

## V1 · 翻译文件到可定位报告

增加 PO 物理行映射、上下文、复数槽、显式标志选择、模糊/废弃/空译策略、多文件/标准输入、文本和 JSON 输出。用序号参数和星号参与的练习检查，真实 Git 摘录通过。把摘录里的 `Wie bitte (%s)?` 改成 `%d` 后，GNU 和本工具均拒绝。练习件的两处问题分别定位到第 13 和 19 行，附对应原文位置，修好后通过。

在 Debian 13、Python 3.12.14 与 GNU gettext-tools 0.23.1 上执行 11 组单测、17 组端到端差分。另对 Git v2.49.0 整份德语 PO 运行两种工具。V1 读出 5,836 条，选择 2,281 条，扫描 2,335 段非空译文；58 个含 `PRI` 宏的条目产生 142 个原文/译文不支持报告。GNU 验证全库退出 0。本轮保留差异基线供独立审查；其余包含合法 `$` 重排的译文没有触发参数差异。此结论只限该版本和这组样本。[整库结果](corpus-v1.json) · [差分](differential.txt)

在本目录复现整库检查（需要 `curl`、GNU gettext 及网络）。第一个运行命令的预期退出码为 1，第二个为 0。对报告的 `files[0].diagnostics` 按 `msgid` 去重可复核 58 个条目。

```sh
curl -fL https://raw.githubusercontent.com/git/git/v2.49.0/po/de.po -o /tmp/git-v2.49.0-de.po
sha256sum /tmp/git-v2.49.0-de.po
python3 -B plural_press.py --json /tmp/git-v2.49.0-de.po > /tmp/git-v2.49.0-de.report.json
msgfmt --check-format -o /dev/null /tmp/git-v2.49.0-de.po
```

独立审查尚待执行。V1 后优先根据真实目录的宏差异及独立反例确定深化目标。
