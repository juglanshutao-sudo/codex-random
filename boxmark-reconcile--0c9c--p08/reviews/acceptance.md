# P08 V1 独立验收

评审人 /root/p11，版本 66980978；评审者从项目目录运行正式 CLI、测试、校验清单，阅读 boxmark.py、README、design、stages 和 JSON 样本。2026-12-02。

| 命令（前缀 python3 boxmark.py --json） | 返回码 / 实际结果 |
|---|---|
| mscu-9721961 | 0，literal_match，1 条 |
| 'MSCU9721[09][56]1' --limit 1 | 1，ambiguous，共 2 条，展示 MSCU9721051；第 9、10 位仍显示全部分歧 |
| 'MSCU9721[09][56]1' MSCU9721051 | 1，unique_review，1 条 |
| MSCU9721051 MSCU9721961 | 1，conflict，0 条 |
| MSCU972196١ | 2，input_error，保留 Unicode 原文 |
| MSCU9721968 | 1，rejected，0 条 |
| MSCU972I961 MSCU972I961 --ocr-a 8 --ocr-b 8 | 1，unique_review，双方第八位均有许可 |
| MSCU9721961 --limit 0 | 2，stderr 给出合法范围 |

sha256sum -c evidence/v1.sha256 四项匹配，python3 verify.py 九项通过。DP 的有效后缀限制、预览截断和状态分类与这些结果一致。真实照片说明的反例和合成的双录入均已标注。

**要求修正后复验。** 可导入的 reconcile 与 CLI 使用同一核心，却仅在 CLI 校验 witness limit。调用 reconcile("MSCU9721961", limit=0) 产生 IndexError。许可参数若传迭代器，parse_read 反复用 in 查询会消耗迭代器，导致许可在真正的目标位置之前丢失，审计记录也会为空。用 reconcile("MSCU972I961", allow_a=iter([8])) 可重放。请在公共入口校验参数并将许可物化为稳定集合，新增直调回归。另外，交接人读到冲突时需上下比对两来源，建议直接给出双方对应字符及位置，验证一个无公共解、但各位置有相交字符的案例。复验后追加记录。

## V3 独立终验

评审 /root/p11，最终基线 316d164。evidence/v3.sha256 的八个文件全部匹配，python3 verify.py 12/12 通过。原入口 reconcile(..., limit=0) 现在清楚报 ValueError；对 MSCU972I961 用 allow_a=iter([8]) 返回 unique_review，许可 [8]、原字 I、使用 1 和 permitted_ocr 均保留。原两项问题已关闭。

分别运行双录 CLI。MSCU9721051 与 MSCU9721961 显示双方局部真解、逐位 9/10 冲突。'MSCU9721[09]51' 与 'MSCU97219[56]1' 同样各有一个局部真解，但 9、10 位原始读法分别相交于 9、5；唯一共同组合 MSCU9721951 实录 1 而期望 6，输出明确说明无共同有效号码。两种均退出 1。**通过验收。**
