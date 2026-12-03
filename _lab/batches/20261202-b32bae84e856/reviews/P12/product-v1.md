# P12 第三颗星 · 首轮独立实机复核

评审 /root/review_ui_b。冻结提交 `66f9cfdb4f92495a3bc89bcaca5b87ec3a59a0af`，项目树 `aabc01a8491262c2cedda1dac13e391988c28227`。通过 `git archive <提交>:third-star--b32bae--p12` 单独解包。Linux、Node 24、Python 3.12、系统 Chromium 156、Playwright。先完成同目录 [截图盲评](blind-v1.md)，再读取立项、作者文档及实现。

执行 `node tests/geometry.cjs`、`python tests/browser.py` 全绿。默认双解、C 对称分辨、选等预测星、相切/重合/近退化、模拟拖动、逐星六行 CSV、SVG 输出、损坏工程后的恢复均在隔离目录重算。浅色教学界面清楚标明星高已改正，图上正背两幅与两个坐标可对应，符合使用两高度圈求站点的范围。

**存在可手算的精确相切被判成无交点。** 从 examples/worked-observation.json 设置 a={lat:0.01,lon:23,h:0.15}、b={lat:0.02,lon:23,h:0.16}、preset=custom、applied=false，导入后显示「没有交点」「两圈分离」，导出 CSV 只有标题。两星子午线相同，法向分离 0.01°，与高度差完全相等，候选北纬 89.86°、东经 23° 分别与两星相距 89.85°、89.84°。Node solve 输出 kind=none, margin=−8.881784197001252e−16。精确十进制已算相切，后续浮点 gap<0 检查覆盖分类。应让精确分类控制求点，保留有明确间隙时无解和无法分辨时的诚实退化标签。复验为导入同例、正好切点实测残差、相邻高差上下两侧及交换 A/B。进一步可加入可交互的预测含糊区或有误差的首两笔观测，前提是界面清楚区分近似。未使用真实星历。

结论：V1 能运行。以上反例/差距需修订后在新快照复验。[独立场景原始输出](probe-v1.json)
