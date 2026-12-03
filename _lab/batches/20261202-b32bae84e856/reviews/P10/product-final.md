# P10 支撑谱 · 独立终验

独立评审为 /root/review_ui_b。被审提交 `321a1f93a7759a59a7974384f42eb1a3559f9639`，项目树 `0329c7ddd14f9988bed7cecb8d046160624bc2ef`。单独从该提交的项目树 `git archive` 解包，使用 Python 3.12、Node 24、Chromium 156 和 Playwright。以下命令均在该隔离副本实际完成并退出 0。

```sh
node tests/score.cjs
node tests/contact.cjs
node tests/rehearsal.cjs
python tests/ui.py
python tests/revision_ui.py
```

首轮的左脚单支撑前移现在报告「左脚起步缺少对侧承托」，可定位修改或以草稿格式导出，播放和成果 SVG、CSV 被正确暂停。改作持重后，右脚始终离地并可输出全谱，撤销能恢复错误状态。原先虚报右脚释放的问题已闭合。再次从手机导入相反的右脚单支撑、右脚向后落步样例，也被具体定位到符号 solo。

选段在真实浏览器内循环到第二遍。独立改选 15/4 到 17/4 拍，跨过第 1–2 小节；导出三条拍位恰为 15/4、4、17/4，重开 JSON 保留两端，再点 B 可回到第 2 小节。作者样例 7/2 至 13/3 的末端脚位和分数拍 CSV 也重验。实际打开桌面与触屏图 evidence/v3/desktop-range.png、mobile-range.png。当前动作在谱上强调，手机对话框列出入段和交接的不同脚位。正常四节谱、八节重开和可编辑错误稿走通。

在固定朝向、离散双脚支撑的教学模型范围内独立通过。人体受力、连续关节动作及舞者学习成效未实测。

[首轮截图盲评](blind-v1.md) · [首轮反例](product-v1.md) · [本轮追加场景的原始结果](probe-final.json)
