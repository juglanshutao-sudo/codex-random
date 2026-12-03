# P05 台站接缝 · 独立产品评审

## V1 初验 · 2026-12-03

评审人为 `/root/field_review`，由 `/root` 指派，未参与实现。核对提交 `48909a1decf4d1664edeee9b382e41688d61d59a` 的项目树 `b13447b8da00d9694072c84cb95595241bca6498`，用该树的独立归档在 Linux、Python 3.12.14 下运行。已读登记、README、数据授权、`seamseed.py`、`clock_axis.py`、测试和 FDSN/libmseed 证据。已核对 V1 指纹，7 项自测全过。

台站档案员收两次片段时，需要知道哪个通道的哪个文件偏移要重读。按 README 的 CLI 对 GEOFON GE.WLF 原观测的 v3 重封装件和坏 CRC 派生件分别导出 JSON，关闭文件再由标准库读取。原件 29 条、12,201 样本，三个通道各有一次容差内接缝。坏件仍可打开全部索引，进程返回 1，剔除偏移 1078 的记录并留下 20.55 秒空段。包内五个修改场景及多文件嵌套检查通过；原 v2 与转换后 v3 的所有样本解码相等是随包 libmseed 日志所载，此次独立运行使用已有 v3 文件。

**需要修复的可信覆盖判定。** 评审生成 CRC 正确、encoding=3、payload 只有 4 字节、头部声明 1,200 个样本、20 Hz 的单记录。一次解析便足以证明它至多包含一个固定宽度 int32。CLI 却退出 0，返回 `coverage_status=indexed`、`issues=[]`，该源同时得到 60 秒可信覆盖。`seamseed.py` 第 95 行仅检查非零样本的载荷是否完全为空。应对 FDSN 已知定宽波形编码判断可容纳的样本数，保留错误记录、文件偏移及 CRC，排除不可能的覆盖。验收应同时使用字节数正确的定宽记录及正常 Steim 实样。

**容差的解释。** 对长度 2 秒的区间，插入其内部一个合法的 10 ns 区间。默认容差 1,000 ns，输出 `overlap duration_ns=10`。第 165 行比较右段起点到先前最远末端的距离，事件却只报告两个区间的实际交集。操作者无法从 10 ns 这一证据说明告警阈值为何被触发。验收时应能根据同一事件中给出的量和单位重算分类，明确完全包含的区间如何处理。

| 参照 | 在本项的交接差距 |
| --- | --- |
| FDSN miniSEED 3 | 头与 CRC 能定位字节损坏；规范另给定宽编码的物理字节数，此次反例说明了它对时段判读的作用。[数据编码](https://docs.fdsn.org/projects/miniseed3/en/latest/data-encodings.html) |
| EarthScope MUSTANG num_gaps | 按预期 UTC 日界核算日首、日尾。V1 只有实收最早和最晚记录之间的覆盖，不能交付全天完整率。[算法](https://service.earthscope.org/mustang/metrics/docs/1/desc/num_gaps/) |
| libmseed 和 ObsPy | 前者可解码比较重封装样本，后者返回间隙时间和样本差。V1 用偏移、CRC、半开区间和理数周期做片段交接，编码级验证仍受上述反例限制。[libmseed](https://github.com/EarthScope/libmseed/tree/v3.1.9) · [ObsPy](https://docs.obspy.org/packages/autogen/obspy.core.stream.Stream.get_gaps.html) |

可从该版本项目目录运行 `python /path/to/product/probe.py /tmp/new-p05`。评审探针会创建测试记录并重开 JSON。V1 结论为实样主路可用，固定宽度载荷可信判定需要修复。[评审探针](product/probe.py) · [实测输出](product/v1.txt)
