# P08 日值旗标簿 · 独立复验

**通过。** 2026-12-02 UTC，独立复验者 `/root/verify_data_final` 使用 Linux、Python 3.12.14 检查了新增的快照重建及推定零敏感性口径，并回归了原有默认输出。原评审通过后，负责人完成了 V2 和 V3。[原评审](review.md)

| 最终源码 | SHA-256 |
| --- | --- |
| flagbook.py | `933073403aa014c4f4ffc1219cad28f824eafc14c27d4a54162c719d904d4be7` |
| extract_sample.py | `e5e66335c74faefb6b206b8113bc4a89e161cf030ea98eaa1c163072bcacf05b` |

原评审留存的 NOAA 全站档共 3,417,390 字节，SHA-256 为 `16fa1e1b0cea7449e907cb9401faf934847bd63bfa68b7fdd3aaf5c1bc1cfe94`。从该文件重建的五行共 1,350 字节，与交付切片逐字节相同，SHA-256 为 `fd68a6f14982746d0fb92f69b5f97c0e6527194a5e860967993d256c041b8482`。直接把小切片送入重建器模拟错误版本，得到退出 2、源版本不符诊断及零字节标准输出。默认参数运行切片，四份产物与 `evidence/sample-v1` 逐字节相同。向切片尾部重复追加首行时，程序定位第 6 行、退出 2，目标目录未发布。[站档下载地址、版本与切片行号](../examples/source.json)

使用完整站档启用敏感性口径，在另一个进程里逐个解读原文件宽 8 的日槽，按公历实际天数截取。逐项核对 CSV 中完整的 155,086 个日期、原整数、十进制值、M/Q/S 标志和来源行，并验证 896 项缺测及 9 项质量排除均与逐日数据对应。月度复算先在原整数域求和，再换算单位或求均值。对 11,887 行逐行核对日历天数、纳入天数、统计值、完整月值。

| 敏感性重放 | 实测 |
| --- | ---: |
| 全站降水月数 | 1,697 |
| screened 纳入的推定零日 | 6,774 |
| 排除推定零导致天数变化的月份 | 489 |
| 由完整变为不完整的月份 | 478 |

复算得到的全部 489 个月份及各自两种天数、是否失去完整性的结果与研究清单逐项相同。1984 年 2 月的降水由 29/29 天变成 21/29 天，两个口径均合计 127.1 mm，替代口径的完整月值为空。六项项目测试全部通过。[逐月研究结果](../evidence/presumed-zero-study.json)

```sh
python -B -m unittest -v
python -B extract_sample.py USC00368449.dly > rebuilt.dly
cmp rebuilt.dly examples/state-college.dly
python -B flagbook.py examples/state-college.dly --out sample-audit
python -B flagbook.py USC00368449.dly --out station-audit --presumed-zero-sensitivity
```

结果对应登记的 NOAA 单站快照、三个选中要素及本工具规定的完整月口径。站档可能继续修订，重演时以输入哈希确认数据版本。
