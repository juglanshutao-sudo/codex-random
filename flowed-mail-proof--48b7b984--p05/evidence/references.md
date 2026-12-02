# 需求、参照与授权

2026-12-02 实读下列资料和原件。本项目的 Python 实现、合成样信、报告与测试均为独立编写，使用项目内 MIT 许可。以下第三方资料从各自来源阅读。

| 资料 | 观察 | 实施取舍与差距 |
| --- | --- | --- |
| RFC 3676，2004-02，§4.1–4.7、§5–7。[原文](https://www.rfc-editor.org/rfc/rfc3676.html) | §4.5 比较连续引用符与空格分隔的引用符；§4.7 展示同一层引文合并；§6 区分固定独立行与有软行的段。§7 记录尾空格损坏。 | 先数引文符再去填塞，记录原行证据。生成时保住固定行，并避免意外签名。比照规范示例构造原创文字的测试。未实现 Unicode Annex 14 的完整断行算法。文档版权声明在 RFC 末尾；本项目不附 RFC 全文。 |
| Mozilla Thunderbird 缺陷 1934823，2024-12-03 至 12-05。[讨论与附件](https://bugzilla.mozilla.org/show_bug.cgi?id=1934823) | 报告人在界面将原始信件与阅读窗并排比对。附件 9441605 有 817 字节。讨论指出软行和空行的合并符合声明；报告人最后调整发件脚本。 | 用原件核实 L7–8、两宽度重读、记录具体源行。不模拟 Thunderbird 排版或修复发件端。附件元数据没有独立许可证；仓库不复制来件与截图，获取后校验完整 SHA。Mozilla [网站条款](https://www.mozilla.org/en-US/about/legal/terms/mozilla/) 描述投稿授权。 |
| NeoMutt MIME 手册、配置参考与 rfc3676_handler，源码文件最后修改 2026-06-15。[部件选择](https://neomutt.org/guide/mimesupport.html) · [reflow_wrap](https://neomutt.org/guide/reference.html#reflow-wrap) · [固定源码](https://github.com/neomutt/neomutt/blob/b5acdcc534a1e8659d44d41b22c79cad677ffb10/email/rfc3676.c) | 可查看单个部件；reflow_text 和 reflow_wrap 分开控制重排与显示栏宽。handler 在引用层切换时清空待合并段，识别填塞与签名。其固定空行分支会先结束打开的段再输出空行。 | 显式部件号、独立栏宽、多制品与行号对照。对软行后的同层空固定行，采用 RFC §6 与真实 Thunderbird 来件展示的段终止解释。无收发、外部 mailcap 或终端分页。NeoMutt 源文件头许可为 GPL-2.0-or-later；不含其源码。 |

观察到的真实需要是解释一处换行显示差异；在归档工作中批量交付校样是由该实例推演的应用场景。基线为编辑手看转义后信件、切换阅读视图并数行。此产品可观察到的改进是从任一输出单元直接读到 MIME 部件及原始物理行范围，不需要发第二封测试邮件。尚未测量节约工时。
