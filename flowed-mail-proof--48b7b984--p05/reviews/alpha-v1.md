# Alpha 独立评审 · 邮件软换行

review_alpha，2026-12-02 UTC。逐文件核对 Git blob，测试冻结提交 `15e0cea2875fbe454b835250dd325a5ce5cb40a6` 的独占副本，Python 3.12.14。运行 `python -m unittest -v`，10/10。另在新临时目录执行 `python tools/fetch_case.py /tmp/alpha-mozilla.eml` 和 `python reviews/alpha-check.py /tmp/alpha-mozilla.eml`。[独立脚本](alpha-check.py) · [原始命令结果](alpha-results.txt)

**真实来件与导出。** 从 Bugzilla REST API 重新下载附件 9441605，817 字节，SHA-256 `ab360a7d195c97ed77ae5d2c2c2dbd212bbab257901dd8614e35342df818ac9e`。分别以 24 和 72 栏从 CLI 保存、打开导出的 reflow.eml 再导出，逐单元比较类别、深度、内容均相同。两次均从 11 物理行得到 10 单元，第 7–8 行合成 30 字节。原创样信的两个部件可辨，显式选 2 获得 fixed 附件。两层引用、去一层填塞后仍是字面的 >、带引文签名，以及合法 QP =20 尾标记，都符合 §§4.1–4.5。真实来件只验证这一封的显示问题。[Mozilla 原始报告](https://bugzilla.mozilla.org/show_bug.cgi?id=1934823) · [RFC 3676](https://www.rfc-editor.org/rfc/rfc3676#section-4.1)

**F1，正文语义错误。** QP 传输中的 `A<SP><SP><TAB><SP><CRLF>B<CRLF>` 被读取为一个段落。RFC 2045 §6.7(3) 要求在解码时删除传输行末的字面空白；真正的正文末尾空格由 =20 表示。前者应当产生 A、B 两个 fixed 行，后者在 DelSp=yes 下得到合并的 AB。当前实现用错误的传输空白作为软断证据，会给编辑提供与真实 MIME 语义相反的行号解释。应先处理传输层空白，再验证和解码 QP，包括被填充的传输软断。[RFC 2045 §6.7](https://www.rfc-editor.org/rfc/rfc2045#section-6.7)

**F2，合法头字段误拒。** `Content-Transfer-Encoding: base64 (archive)` 加合法正文 QQ0K 以 2 退出。RFC 2045 §2 明确允许这些头字段的 RFC 822 注释；结构化 token 可用于识别机制，并校验额外有语义的 token。请检查带注释的 QP 也能正确解码。[RFC 2045 §2](https://www.rfc-editor.org/rfc/rfc2045#section-2)

**F3，栏宽提示。** 宽 8 的单层引文段落（源文本 abcd 软断后接 efg）输出阅读稿一行 `> abcdefg`，实际 9 格，warnings 为空。MIME 行和阅读稿的引用前缀成本不同，当前仅按其中之一判定。将渲染实际阅读稿和传输换行的成本分别核对，可以提示不能再拆的长词并保持单元重读相同。当前未测试字体与字素簇。V3 可直接以 F1 原始字节和 =20 对照作导入、导出、他方解码的固定回归，避免两端使用同一实现掩盖错误。
