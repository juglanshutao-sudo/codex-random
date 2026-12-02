# P06 V3 独立终验 · 通过

2026-12-02 02:12 UTC，/root/exchange_finish，独立评审。git archive 949b9c99dbb738254f275341362df27b73e0512c board-route--f032a235--p06 解至 /tmp/xrfinal/06。Linux 6.18.64，Python 3.12.14，Chromium 156.0.8078.79，PyMuPDF。

- 在归档目录执行 python board_route.py build examples/daybook.obz /tmp/xrfinal/day6，重建 4 张可达板、17 个可见键和 7 条诊断；上游 links.obz 为 3 张板、6 键、0 诊断。find 公园 明示「第 01 页 第 1 行第 2 列 活动 → 第 03 页 第 2 行第 1 列 公园（目标页缺失）」。上游 green 的终点为第 3 页第 2 行第 1 列。旧版本中文 TSV 的两条水路径依然可查。
- 复用初审独立的 /tmp/xr2/clinic.obf，截断 GIF 单独产生 missing_image、clinic、1、1、pic；无图文字照常显示，合法字面量 @@OPTIONS@@ 仍出现在 strong 元素中。执行 python checks/verify.py /tmp/xrfinal/pdf6，通过有效 GIF 像素解码、字面量 PDF 回读、网页断链提示、非对角纸面、键盘焦点和手机宽度检查，报告「7 boards, 34 slots … OK」。
- V3 的纵向索引与横向沟通页实际分别出图。我打开此次重建的 word-index.png 和 paper-2.png，索引页上「公园」下印有「目标页缺失」，饮食板的苹果在第一行第二列、水在第二行第二列，箭头目标页码清晰。再次用 PyMuPDF 独立打开 word-index.pdf，页面均约 595×842 pt；从 TSV 取 17 条完整路径，按去空白的整行精确对比，第一页 9 条、第二页 8 条，每条仅落在一页，两个「水」的按键数分别为 2/3。横向沟通册仍为 4 页。

初审三项和非对角位置问题在此次样例上均复验通过。此次评审覆盖电子纸样；没有实物装订或 AAC 使用者测试。
