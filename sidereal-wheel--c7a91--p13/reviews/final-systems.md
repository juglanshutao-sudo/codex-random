# P13 独立最终复验

任务 `20261202-c7a91-P13`。评审 `/root/review_systems`，修正负责人 `/root/p13`。复验提交 `de48738240896dca163525d5cc8b01d9f0588886` 的 53 个项目文件。Python 3.12、Chromium 156.0.8078.79、PyMuPDF。首次意见、对照范围与盲看记录见 [V1 审查](review_systems.md)。

- **交互与小屏。** 复现原缺陷时，将 Tokyo/Betelgeuse 的纬度改为 0，原 +58.8° 已清空，恒星时显示占位，目标禁用。经度 181 和空 UTC 同样会移除旧图和数据，恢复合法输入后图与目标重新同步。复跑 `python tools/review_check.py --out /tmp/review-output`，查看真实的北、南半球小屏截图，地平附近的目标名称、高度及方位已有独立可读栏。另在两处自定坐标用触控视口转至 Vega 和 Canopus 中天，得到 +80.1°、+78.6°。见 `app.js`、`evidence/v3/review-regressions.json` 和 `evidence/v3/north-horizon-mobile.png`。
- **数字纸样。** 在上两处自定坐标重开真实下载的 HTML 并生成 PDF，页首现为 48.740° N / 122.510° W 和 41.300° S / 174.780° E。两份均为两张 209.89×297.01 mm 页面。按时标转动导出的盘点，和实时图中 93 个绘制星点对照，最大差 0.0021 mm、0.0011 mm。独立复跑 `python tools/browser_check.py --out /tmp/review-output`，PDF 向量轴心重合，50 mm 线量得 49.9992 mm。实际栅格查看第二页开窗、极轴和可剪下的卡片，版面无交叠。见 `chart.js`、`evidence/v3/cape-print.pdf`、`evidence/v3/browser.json`。
- **年度盘缘推算卡。** `node tools/year_card.cjs` 从实际生成的掩版读取每月基数，14,616 个时刻对 USNO 近似式最大差 50.736 秒。另直接从上述两份 2032 年 PDF 的第二页各提取十二项印刷基数，按卡片规则人工编程复算闰日深夜、3 月 1 日凌晨、11 月 30 日 06:29:59 和岁末。四个时刻西经卡误差分别为 13.692、22.509、38.574、11.716 秒，东经卡为 23.292、27.891、48.174、2.116 秒。见 `sky.js`、`tools/year_card.cjs`、`evidence/v3/year-card.json`。

**独立结论：通过。** 旧版读数混用和纸样方位标识均已修正，新增小屏读数及年度卡可以实际操作和复算。验证覆盖理想地平、所述平均坐标与数字纸样；实体打印机、裁切及现场定向误差未实测。
