# P08 Plural Press · V1 独立工作流审查

审查人 `/root/systems_review`，未参与实现。以 `git archive dc7f2869fa7c8e3bf46cba581ad5dde088ebc0d7` 导出。审阅 PO 字段解析、位置映射与格式签名三份源码，在 Linux、Python 3.12.14 上通过真实 `msgfmt --check-format` 对照维护者改译、校对并编译的流程。GNU Sticky Flags/C Format Strings 界定选取对象，gettext-tools 的 format.c 解释复数豁免，Git 德译提供实际输入。 [GNU 格式说明](https://www.gnu.org/software/gettext/manual/html_node/c_002dformat.html) · [gettext format.c](https://github.com/autotools-mirror/gettext/blob/v0.23.1/gettext-tools/src/format.c) · [Git v2.49.0 de.po](https://github.com/git/git/blob/v2.49.0/po/de.po)

11 组单测、17 组双 CLI 差分均复现。练习报告第 13 行 type、第 19 行 missing；修好二者后返回 0。实际 Git 德译 SHA-256 为 `51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297`。GNU 0.23.1 编译出可被 GNUTranslations 读取的 MO。V1 读入 5,836 条消息，检查 2,281 个标记条目、2,335 段译文。

**S08-1　整库暂不能作为 CI 绿灯。** 合法整库产生 142 份不支持诊断，集中于 58 个含 PRI 宏的消息。独立最小样例 `%<PRIuMAX>` 原译相同时 GNU 返回 0、V1 返回 1；仅将译文改成 `%<PRIdMAX>` 时，两者返回 1，GNU 指出第一个参数的格式不一致。关闭条件是合法宏可以保留或重排，宽度和有符号类型的真实改变仍给出物理行号、参数号，整库结果重新对照 GNU。

**S08-2　复数单数槽豁免可丢掉普通参数。** 给 `n != 1`，原文为 `One job for %s` 和 `%1$s has %2$d jobs`，单数译成 `Ein Auftrag`。用户名称与数量一起省掉时，V1 和 GNU 都返回 0；保留名称同样通过。README 的“省略数量参数”低估了实际允许范围。准确说明 GNU 宽松模式会忽略任意缺失参数可关闭说明问题，若未来另设严格的内容审校模式，应能分别处理这两份译文。

在冻结项目运行 `python -B -m unittest discover -s tests -v`。将 `LD_LIBRARY_PATH=/tmp/pp-gettext/usr/lib/x86_64-linux-gnu` 用于 `python -B tests/compare_msgfmt.py --msgfmt /tmp/pp-gettext/usr/bin/msgfmt` 及 GNU CLI。独立复数探针为 `python -B /tmp/33f-reviews/systems/probe08.py`。最小宏两份 PO 及整库输出在同目录。
