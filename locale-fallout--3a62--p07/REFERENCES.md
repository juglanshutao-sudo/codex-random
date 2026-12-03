# 需求、参照与样本

以下页面于 2026-12-02 通过 HTTPS 获取并阅读。项目未访谈译者。

- Debian Installer i18n guide §2.5 记录了改动源模板会使旧译文变为 fuzzy，以及含 fuzzy 的 debconf 模板可能整体显示英文。该指南本页未标注发布日期。2020-12-30 的 podebconf-report-po 手册也记录了发行前通知译者更新 fuzzy/缺译目录的既有流程。由此推断，发布负责人有理由在冻结前区分本次引入的损失和历史欠账。文档记录了流程，本项目中未测量实际团队中的使用频率。[Debian Installer](https://d-i.debian.org/doc/i18n-guide/ch02s05.html) · [Debian 手册](https://manpages.debian.org/trixie/po-debconf/podebconf-report-po.1.en.html)
- GNU gettext-tools 0.23.1。检查了 msgattrib 的属性筛选及单目录参数，运行了 GNU msgfmt 编译已确认、模糊和部分空复数样本。msgattrib 适合筛选每版的模糊或未译词条；计算两版的逐槽关系还需要配对逻辑。编译器用于独立对照，无二进制再分发。[msgattrib 手册](https://manpages.debian.org/trixie/gettext/msgattrib.1.en.html) · [Debian 软件包](https://deb.debian.org/debian/pool/main/g/gettext/)
- Translate Toolkit 3.15.1 的 pofilter 对翻译文件执行可选的质量检查，可配置语言、筛选器、fuzzy 检查并输出待修项目。阅读 Debian 所载上游手册，本项目没有运行该工具。其面向译文内容的检查没有给出两个源码发行树之间的旧键前身。[pofilter 手册](https://manpages.debian.org/trixie/translate-toolkit/pofilter.1.en.html)
- Debian podebconf-report-po 扫描目录取得缺译或过期的语言列表，通过确认后的邮件组织译者协作。阅读 1.0.21+nmu1 手册，未执行任何外发动作；我们的输出定位两版之间具体退步及其来源，供 CI 保存。[podebconf-report-po 手册](https://manpages.debian.org/trixie/po-debconf/podebconf-report-po.1.en.html)
- 本批历史近邻 Catalog Mender 将新模板和一个旧 PO 对齐以迁移目录。翻译退潮线读取已经存在的两版 POT + PO，用编译可用性来统计损失，不写回任何 PO。

## 输入版权与完整性

`demo/hello/{2.10,2.12.1}` 各含 GNU Hello 源码发行包 `po/fr.po`、`po/hello.pot` 原文件。两个版本按发行目录日期分别为 2014-11-16 和 2022-05-29。已从 GNU 服务器独立下载源压缩包，以 `tar -xOzf` 与随附样本逐字节对照。保留上游翻译者、版权和许可声明。GNU Hello 许可为 GPLv3+，许可证全文见 [COPYING](demo/hello/COPYING)。压缩包 SHA-256 如下。

|版本|源码包|SHA-256|
|---|---|---|
|2.10|[hello-2.10.tar.gz](https://ftp.gnu.org/gnu/hello/hello-2.10.tar.gz)|`31e066137a962676e89f69d1b65382de95a7ef7d914b8cb956f41ea72e0f516b`|
|2.12.1|[hello-2.12.1.tar.gz](https://ftp.gnu.org/gnu/hello/hello-2.12.1.tar.gz)|`8d99142afd92576f30b0cd7cb42a8dc6809998bc5d607d88761f512e26c7db20`|

`vendor/polib.py` 从 polib 1.2.0 wheel 解包，MIT，许可全文见 [POLIB-LICENSE](vendor/POLIB-LICENSE)。此 wheel 的 SHA-256 为 `1c77ee1b81feb31df9bca258cbc58db1bbb32d10214b173882452c73af06d62d`。其余 demo 输入为本项目自编。[PyPI 发布元数据](https://pypi.org/project/polib/1.2.0/)
