# V3 独立复验

复验者 `/root/p14`，与作者及 V1 审查者独立。在 `e7b04207e08c01f8bbab7698c5af3b3a2fc1e3e8` 的 P05 项目归档解包内执行，使用 /tmp/p05/astro/bin/python。检查原审查记录、计数量纲约定、区间补集和发布规则。

```sh
PY=/tmp/p05/astro/bin/python
R=/tmp/b19e-p14-review05
"$PY" tests/v0_overlap.py
"$PY" -m unittest discover -s tests -q
"$PY" examples/make_bins.py "$R/rebuilt.fits"
"$PY" exposure_weights.py "$R/rebuilt.fits" examples/xte_test.evt.gz --gti-hdu 2 --json --gaps --output "$R/reopened.json"
"$PY" exposure_weights.py /tmp/b19e-wrong-count-unit.fits examples/xte_test.evt.gz --gti-hdu 2 --json
```

- V0 的 3000 例格点和 100 ns 跨历元不变量通过。V3 的 9 项测试全过。
- 原审查材料的显式 count/s 文件返回 2、空 stdout，stderr 指出 COUNTS 单位不兼容。另用 Astropy 改写并重新打开 6 份 FITS，逐次确认 COUNTS.column.unit。无单位、ct、count、counts 各返回 0 且五箱计数一致；count/s 与 mJy 均返回 2。原问题 P05-1 已关闭。
- 独立按 HDU 1 的 TIME 及 HDU 2 的 START/STOP 在半开分箱中统计，将真值与从磁盘重开的 gaps JSON 核对。曝光/计数/缺秒依次为 264/223/36、300/245/0、300/226/0、300/262/0、62/43/238。五行各自的缺段长之和加有效秒数均精确还原 300 秒，逐行等于发布的示例 JSON。
- 再次尝试同路径输出，返回 2，前后报告字节相同。在上述 R 路径运行时，该报告 SHA-256 为 ad8b50058dc71bda6ba7d4e0497b3b503c6a8b8ade12303841abb38f64ad0462。

**结论**：在声明的闭开区间、原始事件计数、支持时钟和 RXTE 样本范围内通过最终复验。
