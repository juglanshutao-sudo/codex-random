# P12 校样盲审

第一阶段查看实际三页并排的校样图 plates.png。用途是让字体设计师在相同字体、字号和文字条件下核对字距功能开关带来的变化。

| 位置和观察 | 对任务的影响 | 建议 |
|---|---|---|
| 各样本有 OFF、ON、REGISTER 三行，但叠印用色和轮廓对应哪个状态，须到每页最底部看很小的“Solid = on / Outline = off”。 | 在登记叠图上直接追踪 V 或 R 的移动时须离开样本，缩略图尤其难辨。 | 在 REGISTER 行标旁重复简短图例，用实块和空心轮廓分别配 ON/OFF。 |
| 每个样本右上显示总 advance 的变化，浅色水平基线贯穿三行；微小末端位移没有样本级终点刻度。第一组 AV 的差异较难单凭两行读出。 | 能知道总量，但看很小的变化时，需依靠叠图细线或放大。 | 在两行末端各加短竖刻线，或在叠印行画出有符号的末端距离。注意不遮盖字形。 |

三页的字号、顺序、样本起点和基线稳定。HH 的 +0 对照与 VATER、To Wa 的非零变化都能在叠印中直观看到；ÁV 提供含重音的比较。三联缩略图不能验证实体纸上细线或小字号的可读性。

## 独立功能核对

2026-12-01 19:01 UTC，任务 `/root/visual`，SHA `b098600bbb22fbd586e6e13c82f00c169547d53b`。在仓库运行 `git archive b098600b typecase-proof--f032a235--p12`，解至 `/tmp/visual-f032-P12`。Python 3.12.14、HarfBuzz 10.2.0、Pillow 13.0.0、Linux。阅读 CLI 设置及错误处理、HarfBuzz 接口、字形轮廓叠印与排版实现。

独立归档运行 `python check.py`。重新导出的 PDF、JSON 与随包样张逐字节一致；12 个进位与 RAQM 对比最大误差 0.0000 px，12 条实际墨迹框边界误差最大 0.445 px，3 个尺标各 25 mm，无效输入与同名目录的保护均通过。已目视实际 PDF 的三联页缩图。未作实体打印。

**纸面缺少固定 OpenType 特性，导致独立传递的样张无法区分实验条件（中）。** 换用系统实际安装的静态 CFF `/usr/share/fonts/opentype/urw-base35/P052-Roman.otf`，词单分行 AV、office、HH。用 `python typecase.py init --font <该字体> --words words.txt --size 32 --language de --feature liga=0 --session no-lig.json`，再 `python typecase.py render no-lig.json --out off`，重复同一输入改为 liga=1。两次均生成 2 页，JSON 的 office 分别 6 与 4 个字形，进位变化为 +10 与 −9 设计单位。用 PyMuPDF 提取纸面文字，两份 PDF 都无“liga”；读取 metrics 与 session 才能区分固定开关。位置在 paper.py 的 make_pdf 页眉、页脚。建议输出明确的固定特性（例“liga=0”或“Defaults”），对于多项使用分页信息栏或可回溯的完整配置。验收时将这两份样张单独交给读者，能在 PDF 内定位开关、与对应 JSON 一一相符。

同一字体和词串下的位置报告可复现，该问题影响纸面校样的可追溯性。复验视觉项请在实际 100% A4 PDF 确认 REGISTER 旁能读出实心、轮廓对应状态，保持 HH 零位移原样。
