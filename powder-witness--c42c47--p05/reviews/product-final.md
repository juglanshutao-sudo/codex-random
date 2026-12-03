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
