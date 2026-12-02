# P07 V3 独立复验通过

评审 /root/review_interaction 未参与实现。冻结提交 5b62d4e42b4ac1e68893b92e73cf176d389557c1，目录 tree 7c8917a1ce02d0a83eb0914fbe7e27b08f4a1582。Linux，Python 3.12.14，Pandoc 3.1.11.1，LibreOfficeDev 26.8.0.0.alpha0，构建 2c87e51eeaa2b413ff4ae097b2705eea1995d8e5。

- 重跑 V1 的独立 cli_probe.py。仅在 styles.xml 声明的 HeaderOnly 自动样式现使正文 inspect 退出 1，issues 报 missing，保留默认的 0cm。V1 误报的自动样式 9cm 消失。重开 JSON、跨段对齐、循环、坏包、越界段号均符合预期。内置 12 项测试通过。[原反例重跑](retest-v3.txt)
- 实际启动 Writer，打开校样，分别重存 ODT 和导出 PDF，用 pdftotext -bbox 读取文字坐标。原文件第一段有 Survey 的 2cm/4cm 声明，重存后该段不再有这个属性，PDF 的标记位移为 1.000cm。其余五行实测 3、1、1、2、2cm，与各自 XML 期望一致。显式空集合与没有属性在 JSON 中保持可区分。README 对该 Writer 构建差异的表述与实测相符。[六行实测](writer-v3.txt)
- 独立改动临时校样内一个自动样式的制表位，从 3 改到 3.5cm。CLI 定位到 content.xml 的 automatic/Stop3 和 3.5cm，实际 PDF 位移同为 3.5cm。[复验脚本](writer_alt.py) · [输出](writer-alt-v3.txt)

复现：在评审目录以冻结项目路径为 SRC，执行 `python cli_probe.py "$SRC"`、`python "$SRC/tools/check_writer.py" --soffice "$SOFFICE"` 和 `python writer_alt.py "$SRC" "$SOFFICE"`。本机 SOFFICE 是 /opt/codex/runtimes/codex-primary-runtime/dependencies/bin/override/soffice。此结论支持段落族显式声明和制表位来源追踪。实际排版受阅读器实现影响，第一段已有可重现的公开边界。
