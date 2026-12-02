# 使用依据和实际参照

2026-12-01 至 02 读取、下载及检查下列材料。摘录之外的实现为本项目编写。

| 参照 | 实际观察 | 借鉴与差距 |
| --- | --- | --- |
| GNU gettext 手册 [Sticky flags](https://www.gnu.org/software/gettext/manual/html_node/Sticky-flags.html) 与 [C Format Strings](https://www.gnu.org/software/gettext/manual/html_node/c_002dformat.html) | 阅读了 `c-format`/`no-c-format` 的提取与编译检查分工、`%2$d` 重排、`PRI` 宏与替代数字 `I` | 延续上游标志和参数索引。实现 C99 的 84 种宏写法，并用 GNU 验证星号与重排组合。 |
| GNU gettext-tools 0.23.1 [format.c](https://github.com/autotools-mirror/gettext/blob/v0.23.1/gettext-tools/src/format.c#L73-L168) | 阅读 plural 以 `msgid_plural` 为原文的检查代码及严格/宽松选择；实际运行 Debian 的 `msgfmt --check-format` | 逐例差分比较兼容语法；本工具多输出续行级位置和结构化 JSON。当前默认复数省略规则窄于 GNU 的频率分布检查。 |
| Git v2.49.0 [德国翻译目录](https://github.com/git/git/blob/v2.49.0/po/de.po) | 下载原 PO，实际读取 5,836 条活跃消息；抽看第 1172、1797、20900 行起的条目，分别含 `%%s`、多行重排、两个复数槽 | 真实译文用 `$` 调整德语语序，固定次序检查会产生误警。打包可运行摘录，整库暴露了 V1 的宏覆盖差距，V2 修复后用同一目录及单点突变复测。 |
| glibc [printf.h](https://sourceware.org/git/?p=glibc.git;a=blob;f=stdio-common/printf.h) | 阅读本机 `/usr/include/printf.h` 对 `parse_printf_format`、`PA_*` 和 `INT_MIN` 宽度/精度的说明 | 建模 `*` 消费的参数，独立保存物理行。类型检查采用可移植格式类别而非宿主 ABI 的大小。 |

`examples/git-de.po` 原样摘取 [po/de.po 的原始字节](https://raw.githubusercontent.com/git/git/v2.49.0/po/de.po) 第 1–25、1172–1177、1797–1802、20900–20904 行。原作版权及译者署名保留在样例头部，遵循上游 Git 的 GPL version 2。完整许可证见 [GIT-COPYING](../examples/GIT-COPYING)。已检查上游文件 SHA-256 为 `51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297`。`review.po` 为作者设计的练习，不是来自上游的问题报告。
