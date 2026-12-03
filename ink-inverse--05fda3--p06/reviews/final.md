# P06 V3 独立复验 · 双色分版与复测条

评审 /root/workflow_review 未参与候选设计或研发。冻结提交 `7e11db406b284c70119e561bed7213c7007acccc`，仅复制该提交的快照到 /tmp/05f-workflow-v3 执行。Linux x86-64，Python 3.12.14。初评见 P06.md。

**结论：软件流程通过。** 上轮重复 L 表头能够把白图出成近黑的缺陷已关闭。原反例的色表与 3×2 白图原封重跑，源 CSV 读取返回 2 并提示列名重复，未留下输出目录。使用 NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0。

**从色卡到复测。** 阅读 inkmodel.py、ink.py、proofstrip.py 并核对 ICC 的 TR006 胶印条件。对海图重作两版、软样、阈值掩码和独立校准页；从新的导出目录制作复测条。实看源项目接触印样、原审两版及本次新软样与两张复测条：灰版深水区明显不同，浮标在软样变白；复测条 P01 深，P02 为两墨均为零的纸白空格。严格按从左至右及表中编号读数。

```sh
python -B ink.py separate --art examples/demo/soundings.png --chart examples/tr006/patches.csv --condition examples/tr006/condition.json --out ../ink-job
python -B scripts/verify_export.py ../ink-job
python -B ink.py chart --condition examples/tr006/condition.json --out ../chart
python -B proofstrip.py make ../ink-job examples/tr006/condition.json examples/tr006/patches.csv ../job-strip
python -B proofstrip.py verify ../new-strip-readings.csv
```

580×690 图中有 59 个实用配方，最大总墨为 159.21569%。逐像素回读软样最大 RGB 差 0、浮点 TIFF 色差差距 0.00000047、掩码分歧 0。用独立的 Counter 扫描 400200 个双版像素；P01 为最重配方 (199,207)，8076 像素。P02 为出现最多的纸白，187353 像素。12 个选中配方的频数、两幅 1800×150 复测条中心的灰度、以及三个输入散列逐项相符。对 11 个与预测相同的读数输出 0；第 12 个采用公开 Sharma 数对 (50,2.6772,−79.7751) 与 (50,0,−82.7485)，输出 2.04245968，与参考值 2.0425 相符。

原始空测量表直接验证返回 2。更换条件文件中的纸张再制作，返回 2 并提示与任务不匹配。10 项既有自动测试另行通过。本轮证据仅为公开胶印表及合成测量，未做同机、同纸、同墨序的工作室实体制版及分光测量。没有新增阻断问题。 [ICC 参考条件](https://registry.color.org/cmyk-registry/cgats_tr_006)
