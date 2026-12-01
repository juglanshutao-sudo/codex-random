# Versioned evidence

Owner P05, batch 20261201-b19e74a3. Python 3.12.14 on Linux x86_64 with Astropy 8.0.3. The input extract and all outputs are local and redistributable with the included notices.

| Stage | Goal and change | Actual verification | Outstanding |
| --- | --- | --- | --- |
| V0 | Sorted GTI union, cumulative exposure integral, decimal coordinates | `python tests/v0_overlap.py` produced [3,000 oracle matches and a 100 ns cross-epoch check](v0.txt). | FITS ingestion and clock diagnostics. |
| V1 | FITS read-only end-to-end path, clock reconciliation, row-wise exposure and rate, text and JSON, no-overwrite export | [Seven tests](v1-tests.txt), including RXTE real event excerpt, five bins and 1,226 s of GTI coverage. [Input, output and reviewed-source hashes](v1-sha256.txt). | Independent review of timing semantics and failure cases. |

The overlap tests use an enumerated unit grid as their independent reference. The RXTE exposure intervals and counts are checked against fixed values computed from the input bounds and event times. The two tests exercise different risks.

### V2 · 明示单位的校验

主智能体协助实现。评审重现已有速率列被再次除以秒数。修正后对序列化磁盘 FITS 的空单位、三种计数单位和两种不相容单位逐一验证，保留 RXTE 的原结果。[8 项测试](v2-tests.txt)

### V3 · 分箱缺段见证

在二分定位的合并 GTI 上生成每个箱的缺段，核查 200 组小区间与整数点枚举的差集，同时检查时长守恒。用 RXTE 样本确定两个部分覆盖箱的缺段位置。默认输出继续支持原工作流。[9 项测试](v3-tests.txt) · [实际时段](rxte-gaps.json)
