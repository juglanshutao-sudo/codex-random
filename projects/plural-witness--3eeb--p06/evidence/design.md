# 立项与资料查证

批次 20261202-3eeb2655，P06，负责人 /root/p06。本目录为独立项目。调查日期为工作环境的 2026-12-01。

发布前，翻译维护者需要回答的实际问题是“哪个数量会让用户看到这个空词形”。可观察的改善是用一条可复现的数量、词条所在行和索引取代人工在编辑器里猜测数量。下述资料是对已有工作流程和错误报告的直接观察。离线 CLI 能改善该情境的判断是项目假设，未做访谈和市场规模估计。

- Weblate 5.11.1 的 Missing plurals 检查针对未填词形，文档说明某些运行环境会在对应数量显示空白。阅读了检查范围、标识和失败影响。借鉴按条目定位，增加触发数量，与完整在线审校工作流的距离仍大。[检查文档](https://docs.weblate.org/en/weblate-5.11.1/user/checks.html#missing-plurals)
- Poedit 用户于 2026-10-09 提交西班牙语规则争议，给出的表达式含一百万的倍数。维护者回复，Poedit 采用 gettext 的既有惯例，并允许用户自订。实际阅读了原帖和回复。这个案例支持测试罕见整数分支，不能用它判断何种语言规则“正确”。[问题和讨论](https://github.com/vslavik/poedit/issues/930)
- GNU gettext 手册给出头字段、允许的变量和整数索引值域。阅读了手册源码的 plural forms 一节及多语言表达式。glibc 求值器给出 unsigned long、逻辑短路和三元表达式的运行语义。本项目参考 64 位 unsigned long ABI；编译、格式占位符及多种 OS 的完整兼容性属于 GNU 工具链的更大范围。[手册](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html) · [手册源码](https://github.com/autotools-mirror/gettext/blob/master/gettext-tools/doc/gettext.texi) · [求值器](https://github.com/bminor/glibc/blob/master/intl/eval-plural.h)
- 阅读 Babel 2.17.0 的 num_plurals 源码。它比较消息译文数和目录要求；这个检查提供了计数基准。本项目还会检查具体索引、重复、空值和对应数量，保留文件行号。[Babel 源码](https://github.com/python-babel/babel/blob/v2.17.0/babel/messages/checkers.py)

承诺交付读取 PO 的只读 CLI、可被 CI 读取的结果、可复现的真实样本与回归验证。重点难点是还原 C 运算优先级与惰性求值，以及区分超出扫描范围与数学上不可达。预计完整体验为在真实目录中找到一个可解释的规则结论，在缺词形的示例中看到行与触发数量，修复示例后检查恢复成功。无需网络、模型和专用硬件。

数据取自 Django 5.2 管理后台完整波兰语翻译，按其 BSD 三条款再发布，保留原文署名和上游许可证。文件有五条复数消息，每条都有四个索引，表头规则中出现模 10 与模 100。独立手算 0 至 101 得到首个见证分别为索引 0 对应 n=1、索引 1 对应 n=2、索引 2 对应 n=0，这段范围没有索引 3。立项时的关键未知是能否用结构证明把有限实测和全域结论分开。样本 SHA-256 为 ee679feedffead890c309a951800e149ab262274030982b57b46af8de100db81。[Django 原文件](https://github.com/django/django/blob/5.2/django/contrib/admin/locale/pl/LC_MESSAGES/django.po) · [许可证](../examples/Django-LICENSE)
