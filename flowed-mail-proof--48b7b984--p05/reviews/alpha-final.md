# Alpha 独立复验 · 邮件软换行

2026-12-03 UTC，review_alpha。在候选提交 `462ea6b59e729d7fa0dfb4a80cd1a486ba1bc9ad` 的独立快照根目录运行 `python -B -m unittest -v`（12/12）、`python -B reviews/alpha-check.py /tmp/alpha-mozilla.eml` 及 `python -B reviews/alpha-protection.py`。复用本人先前下载的 817 字节附件，重新核对 SHA-256 `ab360a7d195c97ed77ae5d2c2c2dbd212bbab257901dd8614e35342df818ac9e`。[独立保护检查](alpha-protection.py) · [本轮原始输出](alpha-final-results.txt)

F1 通过，QP 字面尾填充得两个 fixed 单元 A、B，显式 =20 得一个段落 AB。F2 通过，含 (archive) 的 base64 头可读出 A。F3 通过，8 栏引文的 9 格不可拆单词会保留全文并报告 unbreakable-over-width。Mozilla 原件真正生成两个输出目录，再打开 24 和 72 栏的 reflow.eml，重读后各 10 个单元，第 7–8 行产生同一 30 字节单元。

独立保护试验核对导出 CTE 为 QP、用 quopri 交叉解码，再给传输行逐一去尾空白或补 TAB+空格，重读的文字、引文深度和签名均保持。原三个问题在测试范围内关闭。保护从本次导出开始；历史文件中若软断标记已经丢失，原意仍不能从来件单独确定。
