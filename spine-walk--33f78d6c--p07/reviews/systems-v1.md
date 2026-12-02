# P07 Spine Walk · V1 独立工作流审查

审查人 `/root/systems_review`，未参与实现。在 Linux、Python 3.12.14 上用 `git archive dc7f2869fa7c8e3bf46cba581ad5dde088ebc0d7` 导出项目。阅读解析器、测试、样书来源与示例编辑脚本；实际运行公开的 Children's Literature EPUB。编辑把目录报告当作重打包后的逐条校样，因此条目编号及可识别的名字都直接影响定位。

项目 9 组单测及四个 V1 文件的 SHA-256 全部通过。自样书开始，真实命令行报告 3 个 spine 项、22/22 可达。演练修改导航后，第 2 项 BIBLIOGRAPHY 报 MISSING_ID、21/22；修正并重新打开，恢复 22/22。对照 EPUB 3.3 的列表模型、EPUBCheck 的跨资源诊断、calibre 的目录编辑工作流。仅将清单内静态目录可达性计入验收，未运行全书 EPUBCheck。 [EPUB 3.3 §7.3](https://www.w3.org/TR/epub-33/#sec-nav-def-model) · [EPUBCheck](https://www.w3.org/publishing/epubcheck/docs/messages/) · [calibre](https://manual.calibre-ebook.com/edit.html#editing-the-table-of-contents)

**S07-1　图片标签丢失。** 在公开样书里把第 2 个条目的文字换成已打包封面图，使用 `alt="Bibliography in pictures"`。输出仍称 22/22，但 JSON 的 `toc[1].label` 为空。EPUB 3.3 §7.3 要求计入非文本后代的标题或替代文字。关闭条件是文本和 JSON 均保有图片的可读标签，并验证含普通文字及图片的混合链接。

**S07-2　标题中的链接被误算为目录。** 在相同样书 nav 的 h2 中加入指向自身 `nav.xhtml#toc` 的链接，真实的目录列表完全相同，报告却变成 23/23；书目的报表序号由 2 变成 3。关闭条件是按主 ol、各 li 的条目标记及下一级 ol 遍历，正常书和标题含链接的书都列 22 项，并保留深层章节的次序。样书另有无链接作者分组，例如 Abram S. Isaacs，供核对层级时使用。

复验命令为 `python -B /tmp/33f-reviews/systems/probe07.py`。脚本将两个变体各自写成可直接用其他阅读器打开的 EPUB。
