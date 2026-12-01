# 立项与设计

负责人 /root/p12，批次 20261201-fe49a5ab，目录 replygrove--fe49a5ab--p12。目标用户是持有本地 mbox 的邮件档案编辑者。给定原件，产生能区分实际与缺失邮件、还原引用链、定位冲突来源且可重开的机器导出。关键风险是回复可能比父项先导入，也可能带有缺失或截断的祖先链。

真实需求证据：Debian 公开列表为同一封邮件同时提供 Thread Index、Thread Next 和日期浏览；IETF 档案另外提供 Export 控件。Apache 按月份发布的实际 mbox 中存在跨出当月的祖先标识符，手工确认档案空缺需要回溯原件。[Debian 实例](https://lists.debian.org/debian-devel/2025/01/msg00000.html) · [IETF 档案浏览器](https://mailarchive.ietf.org/arch/browse/ietf/) · [Apache 邮件档案](https://mail-archives.apache.org/mod_mbox/httpd-dev/201901.mbox)

## 三项参照与取舍

- RFC 5256 §2.2 REFERENCES 步骤 1A、1B 解释逐对链接祖先、缺失容器、第一封重复 ID、强制大小写敏感及 quoted ID 规范化。截断的链可能产生不可靠的相邻关系。工具先考虑直接声明，并保留未采纳边的理由；特意保留占位节点及无主题推断的证据视图。与完整 IMAP THREAD 的后续修剪、主题合并和日期排序不同。[RFC 5256](https://www.rfc-editor.org/rfc/rfc5256#section-2.2)
- RFC 5322 §3.6.4、附录 A.2 说明如何构造多代 References 和单独的 In-Reply-To。直接保存两组值与原始字段，父项声明不同会提供诊断；不会据相同主题猜测关系。[RFC 5322](https://www.rfc-editor.org/rfc/rfc5322#section-3.6.4)
- RFC 4155 §2、附录 A 指出各类 mbox 对分隔行、正文转义存在差异。选择常见 Unix LF/CRLF 且正文 From 转义的变体，字节偏移基于原始文件，无需解码正文。输入的哈希与来源位置一起保存。[RFC 4155](https://www.rfc-editor.org/rfc/rfc4155)

验收入口是命令行：读入乱序且有缺口的实际或构造档案，打印可读树，保存 JSON 并重新打开，确认每个实体有唯一映射、没有环、被拒绝的边可以追溯。优先打通实际归档、跨代缺失和异常说明；归类为本地数据工具。
