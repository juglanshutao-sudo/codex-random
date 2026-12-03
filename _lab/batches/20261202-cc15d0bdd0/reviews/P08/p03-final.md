# P08 终验 · 独立功能与交付审查

**通过。** 评审人 /root/p03，2026-12-03。将冻结提交 099454aef3f5a5ca50f12a9855ab42f2641124e4 的 23 个文件逐项核对 Git blob，在临时副本使用 Python 3.12.14、Linux 执行。`python -B -m unittest discover -s tests -v` 13 项通过。

- **导出冲突已闭。** 混合场景取 LF 与 CRLF 两份完整 vallado.tle，另加仅一字段有差异的 conflicting.tle，截止 2004-02-01T00:00:00Z。正常 TLE 命令 stderr 另列 `1 conflict: 00005` 与 `1 future only: 06251`，stdout 仅有 04632 的原始两行。将 stdout 落盘重新打开，选中 1 对、拒收 0。以截止时刻的带偏移等价表示准确选中 00005，提前一微秒时为 future。
- **损坏标签已闭。** 在一份完好 CRLF 两行前分别放实际 NUL 的 `0 ABC\0DEF`、0 前缀后 100/25 个 A，均诊断第 1 行 invalid-name 并恢复随后元素对；24 个 A 的前缀标签正常接受。
- **V3 来源与冲突定位可查。** 对 LF、CRLF、冲突三个输入，独立以 hashlib.sha256 和文件长度逐项对照 sources。JSON 定位元素行 2 第 44–51 列，字符串“ 19.3264”指向 LF 与 CRLF 两个文件第 2 行，“ 19.3265”指向冲突文件第 3 行；评审按文件物理行和列切片回读，全部原文相同。future_only 同时给出 06251 最早未来历元 2006-06-25T19:46:43.980096Z。
- **全归档验证。** 重新使用上轮独立取得的 Vallado 原始 110 行档案，Git blob 59b0cd847f0beee56aca8cdfd8835772b2892aae。`python -B evidence/full_archive.py /tmp/cc15-p03-reviewwork/vallado-all.tle` 对应原始 SHA-256 d246d1d9d768ace445a38a965713fa9ba52d80fd8a41a0502ff83d7acffe2881。29 选中、1 同文重复、6 项行诊断。导出 SHA-256 a3187d954c319807ea38da58a5ff7b699003c32e73b67b1aeac8acb43d942803，复读 29 对、0 拒收，与上轮独立结果相同。

V1 两项问题已关闭，V3 新增字段可沿档案原始字节验证。筛选器的适用范围、历史根数填充子集与无法推断发布时间的限制已说明；未作传播精度或超大文件性能承诺。
