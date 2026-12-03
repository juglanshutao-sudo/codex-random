# P05 台站接缝 · 产品终验

**结论：支持按台站档案头部覆盖审计范围验收 V3。** V1 中虚增 60 秒和嵌套相交误报警的两个问题，均已在 V2 修复，V3 独立重跑仍通过。

评审为 `/root/field_review`，归属 `/root`，未参与实现。2026-12-03 在 Linux / Python 3.12.14 核对 `git rev-parse 提交:项目路径`，分别解包项目树。V2 提交 `603a7ddea450614e1ea3dd3f9004bc2751713275`、树 `715908a7ab1371aad4f655bcf664a529ed9c5621`；V3 提交 `a4f4d7b7491843bec53a8b609e6231e1d3fbe93a`、树 `1996cd7276824f57155ac461b439619fdf05c945`。在两版根目录均运行保存的 V1 探针，在 V3 根目录运行新增探针 `python /path/to/product/final-probe.py 新输出目录`、`python -m unittest discover -s tests -v`（13 项通过），并检查编码容量判断、实际交集度量和 `window_report.py` 的逐日并集处理。

| 核查 | 冻结版本的实测结果 |
| --- | --- |
| 定宽记录伪覆盖 | CRC 正确的 4 字节 int32 载荷、1,200 声明样本，在 V2/V3 都退出 1、保留记录并标记 sample_count_exceeds_payload；V3 保存容量 1，sources 为空。 |
| 10 ns 段完全位于长段内 | 两版均以实际交集 10 ns 判为 within_tolerance，另列速率变化。1,000 ns 正接缝仍有 3 个。真实档案保留 29 个头和 12,201 个样本。 |
| 跨午夜日表 | 取 2024-04-30 23:59:30Z 至 05-01 00:03:30Z，加一个整个交付均未见的预期源。重开 JSON、daily CSV 和 gap CSV 得 8 个源日、11 个空段，每行缺段总和等于应有时长减覆盖。坏 CRC 变体有 12 个空段，垂直通道 5 月 1 日未覆盖从 21.05 秒增至 41.60 秒，20.55 秒缺口的两端文件偏移为 539、1617。 |
| 正闰秒与整日缺档 | 2016-12-31 指定全日窗口、缺席源输出 whole_slice，未覆盖 86,401,000,000,000 ns。 |
| FDSN 官方向量 | 重新从官方附录下载二进制和 JSON，执行 `tools/check_reference.py`。SID、起点、499 样本、CRC bce85c9c 等 12 字段全部吻合；双文件哈希见原始输出。 |

MUSTANG 的日界完整率有明确的预期时段。V3 已可由用户给 UTC 预期窗口和源清单，并保留容差内的空段以供换算。不同缺口阈值仍会给出与 MUSTANG 不同的计数；本项没有替用户确定应收通道。libmseed 能解码更多编码，ObsPy 可进一步做波形处理；本项的压缩记录以头和 CRC 推断覆盖，压缩载荷的样本正确性仍需波形解码器验证。未来闰秒仍需更新时间表。[FDSN 官方附录](https://docs.fdsn.org/projects/miniseed3/en/latest/appendix.html) · [MUSTANG 定义](https://service.earthscope.org/mustang/metrics/docs/1/desc/num_gaps/) · [libmseed](https://github.com/EarthScope/libmseed) · [ObsPy](https://docs.obspy.org/packages/autogen/obspy.core.stream.Stream.get_gaps.html)

[初验](product.md) · [V2 回放](product/v2-regression.txt) · [V3 回放](product/v3-regression.txt) · [独立窗口探针](product/final-probe.py) · [窗口输出](product/v3-boundaries.txt) · [官方对照输出](product/v3-official.txt)
