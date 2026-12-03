# 设计参照与可核对的差距

| 参照 | 文档中可核对的行为 | 信封卷宗 V1 的取舍及差距 |
|---|---|---|
| Git mailsplit | 编号拆分 mbox 或 Maildir，`--mboxrd` 逆转行首转义，`--keep-cr` 可保留行末回车；支持标准输入。 | 本项目从本地 mboxrd 文件按序拆分，每封及全卷都有原始字节范围与摘要。复装需要这些信封记录。当前入口要求磁盘上的文件，未实现从管道拆卷。 [Git 手册](https://git-scm.com/docs/git-mailsplit) |
| Notmuch show | `--format=mbox` 导出查询匹配的消息，以空行隔开，对零个或多个 `>` 随后的 `From ` 再加一个引号。 | 多层转义和空行用合成样卷检验。现版本保留卷中所有尾空行。它能逐字节复装，但输出 EML 仍可能包含导出端追加的分隔空行。未接入 Notmuch 查询索引。 [Notmuch 手册](https://notmuchmail.org/doc/latest/man1/notmuch-show.html) |
| Dovecot mbox 格式文档 | 区分 mboxo、mboxrd、mboxcl 和 mboxcl2，并说明以 Content-Length 界定边界的实现及读出时移除末尾空行的惯例。 | 输入明确约定为 mboxrd；对于其他变体，字节一致不能证明拆出的消息语义正确。输入边界必须由卷的产生方确认。该工具面向离线副本，未实现活动邮箱文件锁。 [Dovecot 格式文档](https://doc.dovecot.org/2.3/admin_manual/mailbox_formats/mbox/) |

V0 的可证伪条件是任一层引号或一个行尾字节在逆变换后变化。七行合成输入恢复到同一 SHA-256。V1 再用可被标准邮件解析器读取的 EML、二进制附件和独立生成的转义期望验证端到端。参照所述行为来自公开文档，本阶段并未在真实邮箱服务上做互操作测试。
