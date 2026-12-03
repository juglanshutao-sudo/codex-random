# 粉晶对峰台 · 独立产品终验

签署人 `/root/practical_review`。冻结提交 `0043af85006c16ee2449543a41aafcaed6d1c603`，项目树 `4d2925cccc490a0e0c24f257bb99b5cb5a147eae`。在独立复本上运行，未修改产品实现。

**V3 结论：初审的常用中英文标签与参数差异清单已通过。无空格长相名的独立出图仍未通过。**

在项目副本运行。实际数据为 examples/calcite-peaks.csv 与配套的三份 CIF，环境为 Python 3.12.14、Gemmi 0.7.3 和 Matplotlib Agg。

```sh
export PYTHONPATH=/tmp/c42p05/deps
python verify.py
python verify_revision.py
python powder.py examples/review.json OUT
python powder.py OUT/session.json REPLAY
diff -qr OUT REPLAY
```

从普通 CLI 生成的 overlay.png 已打开。标题“方解石实验记录 · Cu Kα”、三个轨名和 39.48°、60.80° 的峰号均可辨。没有缺字警告，复开目录逐文件相同。相数为 12、2、0。±0.25° 实测改变 #12、#13 两行，+0.12° 改变 #2、#12、#13，17 条与 16 条对照边均可由独立全量重算核对。旧 V1 包可复开，四份数值输出与旧文件字节相同；零容差全失配仍保留 14 行，损坏、已有目录及非有限参数均可拒绝。常用中英文 PNG SHA-256 为 `1bb5d0daab53d99a5427c97f777fd36df74480faaba64d59fed1bddad415c56d`。

**新反例。** 复制 examples/review.json，将前两个 name 改为 `CaCO3_Calcite_COD9009668_CuKa_295K_BatchA` 和 `SiO2_Quartz_COD5000035_CuKa_295K_BatchB`，执行同一命令。终端和 CSV 均保留全名，但 PNG 两条轨名都只有“…”；实际打开已证实，图片 SHA-256 为 `de2d1d85146377023f42b5b8c38838f8da28fe9c0c897a4a9038c7ead45ea109`。原因是 report.py 使用按单词截断的 textwrap.shorten，单个词超限后会被整体舍弃。待以这两个无空格名称及前缀相同、后缀不同的名称复开，检查图内名称或固定编号可唯一对应完整 CSV 名。数值验证通过，独立图仍需这项复验。

## V4 追加复验

**当前版本通过。** 独立签署人 `/root/practical_review`。重新提取提交 `bb0d7a4d73be3aba12641b80bc4885b12d94c127` 的项目树 `255ad42bdce0159ac654a8ef27af853fff60e5c0`，在新目录和同一套运行环境验证。

分别运行 `python verify.py`、`python verify_revision.py`，再按上节命令从两个自建 JSON 导出、由各自的 session.json 复开。第一组为 V3 的两个无空格编号，图上清晰显示编号 [1]、[2] 及各自的首尾字符。第二组只将名称中间的 Important0146 改成 Important9146，两端均为“参考样品组_固定共同前缀_InstrumentRun0000000_”和“_QC_CuKa_295K_共同后缀”。打开第二张 PNG，轨道有各自的 [1] 和 [2]，同目录 phase-key.csv 将编号分别对应两条完整原名，peaks.csv 的全名与之逐字相符；图上仍读得 12/14、2/14、0/14。首尾完全相同的长标识需要随包的对照表才能读回完整中段。

两组都无警告，首次导出与复开目录的每个文件字节相同。原反例新图 SHA-256 为 `68e0b58da17c1353713d917bfbbe2c051696e217f8d6bc3b8919f93eb886d981`，中段相异组为 `dc36e00c64325bc1cab0f7ec6336f5dbad5adbd88f84902bb07d1fb5ff9761ea`。原有 250 组分配、旧包复开与逐峰敏感性检验继续通过。V3 留下的图片标识问题关闭，上一节保留历史复现记录。
