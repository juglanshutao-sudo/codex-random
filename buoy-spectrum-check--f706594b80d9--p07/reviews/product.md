# P07 独立产品评审

评审任务为 create_batch / 20261202-f706594b80d9 的普通产品评审，执行人为 data_review，向 /root 报告。2026-12-03 UTC，Linux 6.18.64，Python 3.12.14。V1 提交 `31a07935b199c90dbfdcc86daf55d48542a9ba42`，项目树 `c46ffb577f9b953df66bb09af06b2e3b7b30995f`。先使用 `git rev-parse 提交:项目目录` 确认树对象，再从 `git archive 提交:项目目录` 提取独立临时副本，以下观察均来自该版本。

## 实际操作与参照

运行 `python spectrum.py --out normal`；2005 年 45/45 匹配，43 条在阈值内，2 条超差。重新打开 summary.json，波高平均绝对差 0.002568915964231561 m，最大 0.007030895936039672 m。改用随附两份 2023 CSV，`--time-seconds 2400 --out offset`，12/12 匹配，2 条在阈值内，10 条超差。分别调用 `python tools/extract2005.py --cache SOURCE_DIR --out raw` 和 extract2023.py，SOURCE_DIR 为保存 NOAA 原始 NetCDF 的目录，重提取得到的 5 个 CSV 均与项目文件逐字节相同。11 个自动测试通过。源码按频带宽度求和，保留缺测与时间歧义的状态，图与逐行 CSV 可以追到同一站点、时刻。两份标准产品来自同一浮标，不能用该对照证明外部仪器的准确性。[NDBC 频谱页](https://www.ndbc.noaa.gov/faq/wavecalc.shtml)

## 发现 P07-1 · 恰好达到阈值 · 中

取频谱示例的原表头，仅写入一行，station=X、utc=2005-01-01T00:00:00Z，密度列全为 0，0.0325 Hz 列为 50。标准 CSV 的同站同刻一行填写 WVHT_m=2.02，DPD_s=APD_s=30.769230769230766。执行 `python spectrum.py --spectra threshold-spectrum.csv --bulk threshold-met.csv --out threshold`，使用默认 0.02 m 阈值。

该带宽为 0.005，m₀ 恰为 0.25，Hm0 恰为 2 m，因此高度差正好达到阈值，两种周期残差为零。文档约定只有超过阈值才标记。实测 observations.csv 记录 Hm0=2.0、dH_m=-0.020000000000000018、status=exceeds、issues=OVER_dH_m，且该行进入 exceptions.csv。差来自浮点相减，可能制造复核人员需要追查的假警报。建议在比较时处理由输入与计算舍入产生的若干 ULP，保留原始残差列，并测试刚超过阈值仍能正确报警。

责任人为 P07 作者，发现人为独立评审 data_review。V1 的两个实测档案重放成功。P07-1 已报协调者，待修正后复验。
