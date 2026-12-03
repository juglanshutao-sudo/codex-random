# 需求与参照

查阅日期为 2026-12-02。三份材料均已读到以下所列的章节。Dovecot 两个页面来自 main 文档，页面自注为预发行版，本次查阅的是手册，未在本机运行 Dovecot。

| 参照 | 实际查阅和已有能力 | 对本项目的影响和边界 |
|---|---|---|
| [Dovecot sieve-test(1)](https://doc.dovecot.org/main/core/man/sieve-test.1.html) | DESCRIPTION 与跟踪说明，脚本在给定消息上产生动作清单，默认只演练，可用跟踪调试。 | 对象是调整投递行为的管理员。一次脚本及一封信提供真实的现有核验流程；本项目按相同文件名配对两个版本。Dovecot 提供更全面的引擎及系统配置。 |
| [RFC 5228](https://www.rfc-editor.org/rfc/rfc5228.html) | §2.4.2.2 的折行与不合法测试字段名，§2.7 的 MIME 与默认比较器，§2.10.2–3 的隐式 keep 与去重，§3–4 的控制和动作及 §5.7 的多字段、空键和缺失字段。 | 设计人工真值，包括匹配第一条以后的同名字段和嵌套 stop。规范描述投递语义，没有提供按归档批量比较两版规则的制品。本地模型只实现 README 所列语法。 |
| [Dovecot sieve-filter(1)](https://doc.dovecot.org/main/core/man/sieve-filter.1.html) | DESCRIPTION 将已存邮件因规则缺陷误分作为使用情境；可对整个源邮箱执行一个脚本，默认模拟，也能依配置执行变更。 | 这是存档重放的公开需求证据。这里输入独立 .eml 目录，固定输出双版本差异和命中源行，未接入其存储或引擎。 |

## 需求验收

现有替代方案是逐封用 sieve-test 试两次，或对同一源邮箱用 sieve-filter 模拟两次并手动配对。观察量是能否从两份脚本和一批固定邮件直接得到改变的文件名及造成变化的条件。演示只需一次命令，7 封邮件中 2 封改变、其余 5 封的最终去向保留。输入为小型技术验收集，未测量生产误投比例或人工节省时间。

## 样本和许可

07-cpython.eml 从 CPython v3.12.0 的 Lib/test/test_email/data/msg_01.txt 原样取得，只更改存放文件名。SHA-256 为 c15a3a17f6b65e9c51c58ed3a79d12bc517f867321ed118e5dc7b5c3a1ed7d4b。附上同一版本的完整 [上游许可证](examples/CPYTHON-LICENSE.txt)。原始测试信使用示例地址；不将其描述为生产用户档案。[源文件](https://github.com/python/cpython/blob/v3.12.0/Lib/test/test_email/data/msg_01.txt)

其余 6 封为本项目编制的合成验收邮件，使用 example.org 地址。脚本、实现、报告均由本项目编写。三份参考只用于技术核对，本项目不分发 Dovecot 程序或手册原文。
