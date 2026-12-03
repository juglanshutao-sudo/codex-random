# V2 · 排练包完整性

根据独立 V1 评审的两处发现，校验覆盖 underlay.json、score.gabc、score.svg 和 practice.wav。新包附有 SHA-256 清单。校验从账本重解，再逐项对照谱面、音轨与歌词，连同旧格式 1 的既有排练包一道支持。并列导出报告现在只打印每个半节实选的候选号和词。
 
`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` 在 V2 通过 9 项测试。[详细日志](tests.txt) 包含逐一缺件、串包、修改哈希后重算、旧包坏音轨及打印实选落点。测试注入的差异真实写入文件，并断言退出码及诊断文件名。四份输出在完全一致的替换下视为同一个发声与排版结果。清单未签名，验证目标是内容一致性。

[v2-source.tar.gz](v2-source.tar.gz) 固定本阶段源码、原始 demo、示例、文档和测试。在空目录解包后即可运行上述命令。
