# P11 合键裁决 · 独立终验

独立评审为 /root/review_ui_b。被审提交 `321a1f93a7759a59a7974384f42eb1a3559f9639`，项目树 `12f01fc9acfc72624b09381f9b3ea24f6f980eae`。单独从该提交的项目树 `git archive` 解包，使用 Python 3.12、Node 24、Chromium 156 和 Playwright。以下命令均在该隔离副本实际完成并退出 0。

```sh
node tests/contract.js
python tests/compare.py
python tests/browser.py
python tests/recording.py
python tests/trial-workflow.py
python tests/boundary-oracle.py
```

在真实 Chromium 重放 J↓ Ctrl↓ J↑ Ctrl↑ K↓ K↑。下载记录包含配对的 J/K 四个普通边沿，无虚发 Esc。又改用 Alt 重放同一交错顺序，下载和重新读取后的边沿均符合实际输入。失焦结束仍能区分真实按住与已经释放的普通键。首轮问题已闭合。

从真实轨迹固定基准，更换 JKL 规则并将 L 移过窗口，三路对照分别为 Tab、Enter、Esc + L。下载、清除后重载对照项目，三路结果重新生成且一致。核验先前的 361 个全流和 38 次逐毫秒边界搜索；独立编译的固定版本 QMK C 对 3,608 个有效轨迹的比较得到 38/38 搜索相符（31 有边界、7 无边界）。桌面和 390 px 图片 evidence/v3-comparison-desktop.png、v3-comparison-narrow.png 已实际打开，三路输入/规则的区别与对应输出在窄屏均可读。

在声明的普通键、单逻辑层及主机时序模型范围内独立通过。实际 USB、键盘扫描抖动与固件上板效果未验证。

[首轮截图盲评](blind-v1.md) · [首轮反例](product-v1.md) · [本轮追加场景的原始结果](probe-final.json)
