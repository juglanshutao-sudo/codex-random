# 压力回线 · 压力表校核台
面向拿到一轮升、降程读数的机电实验课学生和台架记录人员。打开 [index.html](index.html)（在 GitHub 下载原文件后双击），直接试用六点合成示例，或把 Excel 三列复制进来，点击「分析读数」。不需要联网、账号或安装依赖；不会连接压力表或上传数据。

```csv
reference,up,down
0,0.12,0.26
20,20.36,20.79
100,100.26,100.28
```

## 怎么读
- 每个参考点须配对实际从低侧、从高侧接近时的示值；导入数据按参考值递增排，不是把降程的采集顺序原样粘贴。三列用同一压力单位；单位下拉只标注，不做换算。
- 红线是升程示值减参考值，青色虚线是降程示值减参考值。阴影是设定的示值误差带；竖段标记两个方向差距最大的点。方向差取两个示值之差的绝对值。
- 报出的百分数分母是实测参考跨度，不自动等同满量程。端点差用于提醒零漂或未稳定等可能；单轮不能归因或计算不确定度。没有标准或台架验证，这不是校准证书，也不提供合格判定。

## 需求和三个参照
- [Fluke 的模拟／数字压力表核验工作流](https://www.fluke.com/en-gb/learn/blog/calibration/verifying-process-gauges-analog-and-digital)：在台架逐点比较参考量与示值，等待稳定。这里只处理记录后的数据，不承担设压或采集。
- [WIKA 压力表手册](https://www.wika.com/media/Operating-instructions/Operating-instructions/Pressure/Pressure-gauges/oi_1000_6d_en_us.pdf#page=5)：区分示值误差与上下行差。项目分别算峰值和超门槛点，而不是把两项合并；产品允许误差或温度等影响不在工具中自动设定。
- [NIST 压力测量指南，第 77 页](https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nisthandbook150-2H.pdf#page=77)：提醒升降差可能来自零点偏移，不能直接认作滞回；工具显示两端闭合情况，但不替人归因。

## 复现与证据
`node build.mjs` 生成离线单文件，`node --test model.test.mjs` 检验计算、输入边界和阈值。可选：以 Python 的 Playwright 和本机 Chromium 运行 `CHROME_BIN=/path/to/chromium python browser_test.py`，验证实际页面、导出行为与小屏无横向溢出。Node 24.24 / Chromium 158 实测；[桌面截图](evidence/desktop.webp)，[390 px 截图](evidence/mobile.webp)。未在实体手机、真实压力表或校准台架验收。

V0：固定合成六点及手算预期；V1：严格解析、两项指标和阈值；V2：回线、端点提示、导出、修改输入后清除旧结果；V3：键盘重跑、离线导出、窄屏检查，增大手机图表字并复验。实作与测试为 Fairy 在 Dot 内完成；独立评审待补。这是本次试做的 P01，不计为整批验收或正式的探索研发项目。

0.1.1：修正十进制读数刚好等于阈值时误计超限。超限比较使用录入的精确十进制值；图表和 CSV 数值仍用浮点表示。以 100 到 110 为参考跨度、阈值 2%，实测 100.199 / 100.2 / 100.201 三档分别给出不超／不超／超；Node 与浏览器均复验。
