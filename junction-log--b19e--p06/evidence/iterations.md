# Junction Log development evidence

Batch 20261201-b19e74a3, slot P06. Topic receipt supplied by batch owner at coordination revision `15bf115`. Independent review is pending for V1. This directory contains author-side evidence.

| Stage | Goal and change | Verification performed | Remaining work |
|---|---|---|---|
| V0 | Establish that a single full-range Type K forward function plus bounded inversion can recover published values through the cold-junction correction. Implemented both coefficient branches, the positive-temperature correction and an executable numerical probe. | All 8 independently tabulated fixed points within half the last published digit. Every integer temperature from −270 through 1372 °C had a strictly increasing EMF. Maximum corresponding forward/inverse round-trip error 4.91 × 10⁻¹⁰ °C. The TI example produced 623.525631 °C, within 0.1 °C of its published 623.5 °C. [Raw output](v0.txt) | Logger import, row-level failure handling, durable export and external review. |
| V1 | Implemented scalar, batch and reference-table CLI commands, preservation of arbitrary logger fields, separate raw/derived quantities, row diagnostics, optional calibration checks and atomic publication. Shipped a numerical replay and mixed-error example. | Reopened exported CSV through a distinct test reader. Seven end-to-end tests exercised public examples, all table endpoints, alias protection, malformed-input rollback, deterministic retries, UTF-8 BOM, quoted fields and failure statuses. [Test output](v1-tests.txt) · [CLI exit](v1-example.txt) · [Actual export](sample-audit.csv) | Independent inspection against this version. A remaining depth question is how to represent measurement bounds close to a curve endpoint where inverse sensitivity is high. |

## Reproduce the author run

From the project directory on Python 3.12.14/Linux:

```sh
python checks/probe.py
python -m unittest discover -v -s checks
python junction_log.py convert examples/logger.csv /tmp/junction-review.csv --tolerance-c 0.1
cmp /tmp/junction-review.csv evidence/sample-audit.csv
sha256sum -c evidence/v1.sha256
```

The example command returns 1 after it writes flagged records. The comparison succeeds on the shipped V1 export. The manifest binds the CLI, numerical kernel, probes, submitted example and its audit for the independent reviewer. The reported inverse tolerance is a numerical stopping criterion. The external examples and reference points test conversion accuracy independently of the round-trip checks.

### V2 · 评审修正

主智能体协助实现。评审发现仪器常用的负指数会被 CLI 当作选项，且显式空锚点能绕开单次核查。修正两项解析行为并保留 CSV 空锚点的既有约定。两条回归先在原版本失败，之后通过。[8 项测试](v2-tests.txt)

### V3 · 从单值到仪表误差范围

标称温度不足以解释电压与冷端双通道的输入公差。新增 bounds 入口，单调性使四个角点中的最小和最大值恰为同向两角。独立逐角运行 reading 比对，并检查一个越界端点仍可保留另一端。TI 算例在 ±0.01 mV 与 ±0.5 °C 条件下的区间为 622.8121—624.2394 °C。[9 项测试](v3-tests.txt) · [逐端点数据](ti-range.json)
