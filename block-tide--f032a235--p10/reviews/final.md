# P10 独立终验

评审 /root/proof_final，2026-12-02。Linux、Node v24.22.3、Python 3.12.14、Chromium 156.0.8078.79。以 `git archive 8031ec363b24006e2928bf385e6c8bdfccf7b016 block-tide--f032a235--p10` 提取归档。运行 `node tests/spike.mjs`、`node tests/verify.mjs examples/worked-plate.json examples/worked-plate.svg`。三母版、三规则、两相位、100 步及三处刻痕的 18 种组合可复演；11 类非法文件被拒，例作 SVG 可从 JSON 逐字节还原。

在归档内运行 `python3 tests/browser.py --out /tmp/tide-final`，随后运行 `python3 reviews/edition-check.py /tmp/tide-final`。公开工作台的 SVG/JSON 文件都可下载，复算第七代 8,064 格与下载 SVG 的墨迹逐格吻合，逆行准确返回初始位图。浏览器用键盘选格落刻、换规则、调墨、双向播放、导入坏档再执行有效检查。390×844 触屏模拟可以按坐标落刻，导出按钮标有代数，恢复后状态随操作更新。目视第 12 代的三栏截图，未刻、工作印、差值在同一窗口；新增 4 格、消失 2 格可从图例及六个差值格核读。手机第 2 代的单格差异也清楚可见。

新增独立压力例 `python3 reviews/comparison-check.py .`。以 12×8 环面、非默认随机置换、相位 1 和五个时刻的七个刻痕，另写逐块演化器分别推演有刻痕和无刻痕两条轨迹。通过公开文件导入与前进、后退控件，从浏览器 canvas 实际读取差异颜色并还原到全幅。0→8→0 共 17 帧的 1,632 个格位全部相符；第 8 代新增 24 格、消失 13 格，回到零代恢复新增 1 格、消失 1 格。结论：通过。手机验证使用触屏模拟；未做实体版印。
