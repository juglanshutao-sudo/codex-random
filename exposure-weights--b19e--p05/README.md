# Exposure Weights · 天文观测有效曝光

把光变曲线的每个观测分箱与 FITS 好时间区间（GTI）相交，得到可用秒数、覆盖比例以及每个有效秒的计数率。适用于核对射电/X 射线计时流程中的间断曝光。输入保留在本机，报告可作为另一条分析流水线的输入。

## 运行真实样本

需要 Python 3.11+ 和 Astropy。本次验证使用 Python 3.12.14、Astropy 8.0.3、NumPy 2.3.5。在项目目录运行：

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python exposure_weights.py examples/rxte-bins.fits examples/xte_test.evt.gz --gti-hdu 2
python exposure_weights.py examples/rxte-bins.fits examples/xte_test.evt.gz --gti-hdu 2 --json --output my-report.json
```

示例中的 RXTE 观测摘录含两个同名 GTI，各自的终点相差 4 秒。命令显式选取从零开始的 HDU 2。筛选该区间保留 1,000 个摘录事件中的 999 个。五个 300 s 分箱的有效秒数依次为 **264、300、300、300、62**，最后一箱计数 43，计数率约 0.693548387 count/s。样本旨在演示曝光核算，科学分析应使用任务档案的完整产品。[数据来源与重建方法](examples/README.md) · [已导出的 JSON](examples/rxte-report.json)

## 自己的 FITS 文件

```bash
python exposure_weights.py bins.fits screening.fits --bins-hdu RATE --gti-hdu STDGTI --json
```

两个参数可以指向同一个文件，也可分别给出本地 FITS 或 gzip 压缩 FITS。HDU 可用唯一名称或索引选择，默认分别为 RATE 和 GTI。软件使用 Astropy 读取 binary table 和 FITS 列缩放。有效输入有以下三种分箱表示：

| 分箱列 | 区间解释 |
| --- | --- |
| START、STOP | 两个边界，列可有不同时间单位 |
| TIME、TIMEDEL | 由时间列及每行宽度确定；固定宽度也可从 TIMEDEL 关键字读取 |
| 固定 TIMEDEL 关键字和数据行 | TIMEZERO 为第一个标签，之后按 TIMEDEL 前进 |

TIMEPIXR 表示时间标签在分箱中的相对位置，默认 0.5，0 为左边界。GTI 表需要 START 与 STOP。每行 COUNTS 可选，须为已经按**同一组 GTI**筛选的非负整数。若手头只有已校正 RATE，可使用生成的曝光列进行核对。已有的 RATE、FRACEXP、死时间、背景和有效面积修正不参与计算。GTI 覆盖时间与仪器活时间在存在死时间时可能不同。[OGIP 分箱与曝光约定](https://heasarc.gsfc.nasa.gov/docs/heasarc/ofwg/docs/rates/ogip_93_003/ogip_93_003.html)

**时钟处理。** 时间相对于分箱表的 MJDREF、以秒输出。每个表分别读取 MJDREF 或 MJDREFI/MJDREFF，TIMEZERO 或 TIMEZERI/TIMEZERF（默认零），关键字偏移使用 TIMEUNIT，列值使用 TUNITn，缺失时使用 TIMEUNIT。先计算历元差再加列时间。扩展中的计时声明优先，缺失的计时项可从主头读取。两侧必须有相同的连续 TIMESYS 和相容的 TREFPOS/TIMEREF、CLOCKAPP。支持 TT、TAI、TDB、TCB、TCG 和 GPS。同为本地时钟且 TELESCOP 不一致会中止；两侧均缺 TELESCOP 会提醒核对观测地点。单位为 s、d、ms、us、ns、ks、min 或 h。UTC、未知时标、专用列时间坐标和非零 TIMEOFFS 会带有转换提示并中止。输入浮点列的原始量化误差仍然存在。

**区间和结果。** 重叠、重复及相邻 GTI 合并为半开区间。相同起止的 GTI 长度为零，倒序 GTI 和非正宽度分箱报错。GTI 并集按开始时刻建立累计曝光索引，每个分箱用两次二分查找求交，支持乱序和重叠分箱。报告按原分箱行序输出。分箱重叠时，每一行独立测量，同一秒可以计入多个分箱。GTI 为空时各分箱曝光为零。

- `good_s` 是落在 GTI 内的秒数，`fracexp = good_s / duration_s`。
- `rate_count_s = counts / good_s`。零曝光或无计数值时输出 JSON null。零曝光还有正计数时标记 `counts_without_exposure`，提示检查输入筛选和时钟。
- JSON 的时间、比例、速率用十进制字符串，计数用整数或 null；文本表的比例和速率显示 9 位有效数字。报告含原文件参数、HDU、两套时钟、GTI 并集总长及提醒。
- 成功退出码为 0，输入、计时或写入错误为 2。现有报告路径会被拒绝覆盖；写入新路径时通过同目录临时文件及硬链接一次发布。此选项需要支持硬链接的文件系统。

## 验证

```bash
python tests/v0_overlap.py
python -m unittest discover -v -s tests
python examples/make_bins.py rebuilt-bins.fits
python exposure_weights.py rebuilt-bins.fits examples/xte_test.evt.gz --gti-hdu 2
```

V0 使用离散格点 oracle 对照 3,000 个区间，再检查跨历元的 100 ns 偏移。端到端测试检查公开 RXTE 摘录、混合时间单位、变宽与隐式分箱、零曝光、空 GTI、时钟冲突、同名扩展和报告保存重开。[阶段证据与版本](evidence/README.md)

## 立项依据与参照

负责人 P05，批次 20261201-b19e74a3。针对需要在中断观测上核对曝光与率的计时分析者。NASA ASCA 流程直接用 GTI 覆盖比例筛选分箱，默认要求至少一半落入 GTI。独立 JSON 可帮助定位部分覆盖的具体行，这是基于该工作流的设计判断。对照日期为 2026-12-01。[ASCA light curves](https://heasarc.gsfc.nasa.gov/adfwww/asca/processing_doc/proc/rev2/latest/lightcurves.html)

| 实际查看的参照 | 实现和范围 |
| --- | --- |
| [NASA OGIP/93-003 格式规范](https://heasarc.gsfc.nasa.gov/docs/heasarc/ofwg/docs/rates/ogip_93_003/ogip_93_003.html) | GTI 边界和定宽、变宽时间分箱，关注单条输入曲线的逐箱审计。 |
| [HEASoft/XRONOS lcurve 帮助](https://heasarc.gsfc.nasa.gov/docs/software/lheasoft/help/lcurve.html) | 借鉴其部分曝光处理。这里单独给出 GTI 覆盖和归一化率，周期、仪器校正和再分箱属于其他工具。 |
| [Stingray 2.2.10](https://pypi.org/project/stingray/2.2.10/) | 实际读取其 RXTE 测试文件，核对有同名 GTI 时的选择，并保留公开样本以便离线重现。 |
| [Astropy FITS 表文档](https://docs.astropy.org/en/stable/io/fits/usage/table.html) | 使用 Astropy 二进制表读取器，计时语义和区间计算由本项目实现。 |

本项目交付可运行 CLI、来源样本、重建脚本、可重开的 JSON 和回归测试。重点难点为跨历元的小偏移精度及重叠 GTI 去重。相较同仓库的行星测光分析，本工具计算筛选窗口与观测分箱的交集。原始数据和依赖许可见示例说明。新增源码和测试按 MIT 许可发布。

## 追查部分曝光

`python exposure_weights.py examples/rxte-bins.fits examples/xte_test.evt.gz --gti-hdu 2 --json --gaps` 增加每个分箱内未曝光的半开时段 `gaps_s`。首箱缺 36 秒，末箱缺 238 秒，三个中间箱完整。时间原点沿用报告的 MJD；分箱缺段之和与有效曝光相加等于箱宽。未指定该选项时保留紧凑的原表。COUNTS 未注明单位时按列名解释为事件数；接受 ct、count、counts，拒绝已经归一化的速率及不相容量纲。[实际缺段报告](evidence/rxte-gaps.json)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
