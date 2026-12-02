# 研发验收

## V0 · 各尺度独立寻找几何见证

先记录[实验目标与通过条件](evidence/V0-plan.md)，再实现面积计数、原始距离和独立反向采样枚举器。执行 `node tests/core.test.cjs --evidence`，全体 2×2 图对 × 两尺度 × 四组开关的 2048 项全部一致。确定性反例中，原尺度最小差异 18/64，相同见证在 2×2 得 10/64，但重新优化得 4/64。已知旋转平移同构得到 0/64。条纹/棋盘原尺度 32/64，1×1 为 0/64。[逐对原值](evidence/v0-trials.csv) · [图像与变换](evidence/v0-witness.json)。当时未验证浏览器与导出。

## V1 · 可编辑样签和完整图版交付

比较过四种界面：抽屉式索引利于找作品，计算尺式矩阵便于数值逐对检查，显微镜叠片强调单对几何误差，印刷校样张能同时看真实平铺密度和整组输出。选用校样张。手机先选样签，再在下方编辑。键盘可进入每枚样签与母格，以方向键移动焦点。无需动画传达状态。

落实 2–9 枚样签编辑、历史记录、改名排序、每尺度对齐和差图、JSON 往返、本地恢复、A4 SVG。执行 `node tests/model.test.cjs` 检查 14 种非法模型、60 个对称比较及 120 幅按见证重建的图像。执行 `python3 tests/browser.py --evidence evidence`，真实 Chromium 完成选样、翻格、旋转反相、撤销重做、复制删除、改名、排序、两类导出、新上下文重开、拒绝坏文件、手机触摸和独立打开 SVG。[记录](evidence/browser-run.json) · [输出样签](evidence/demo-plate.svg)。

已查看桌面、手机、检查器和手机编辑器四张实际截图。尚无物理印样和参与者测试。交独立审查；V2/V3 需由真实意见和实际补测更新。

## V2 · 根据独立审查修复最长标签越界

[独立评审](reviews/review_games.md) 在 `7a906e51b3329f66bde99f40d40f8f6f63439ad0` 发现最大合法标题与名称使手机文档变宽，并在印版上截断/串入邻签。先在原代码运行 `python3 tests/layout.py --baseline` 复现。320 px 设备上最长 48/28 个 W 把文档扩至 619 px。下载的 SVG 中，标题右端 351.14 mm，第一张签的名字右端 129.69 mm（框边 99.67 mm）。宽度混合的 Unicode 标签也越过 99.67 mm。

HTML 标题允许断行，编辑入口保留全值。SVG 根据实际字形进宽和预留印刷区域定字号，并将进宽固定在 SVG 中。执行 `python3 tests/layout.py --evidence evidence`。三个用例（短名、最长 W、汉字/拉丁字母等混排）均在 320 px 内。最宽标题右端 255.71 mm，到计数左端 262.49 mm 还有 6.78 mm。最长名称右端 97.27 mm，距框边 2.39 mm。检查同时覆盖屏幕 SVG、实际下载后独立打开的 SVG、完整编辑值。[前后实测](evidence/v2-after.json) · [320 px 长标题](evidence/v2-mobile-wide.png) · [SVG](evidence/v2-max-label-plate.svg)。

## V3 · 输出可独立复算的全版缩印报告

参照 W3C G111 的去色后检查和 Highcharts 把图例与纹理共同理解的用法，V1 手工切换四种尺度时可能遗漏某一对。新增全版比较，分别记录几何同构与只在缩印后产生的重叠，从每个尺度直接回到疑似样签与差图。保存的 JSON 附原始行、变换开关、所有距离及可重放见证。实现独立的 Python 枚举验证器。

执行 `python3 tests/audit.py --evidence evidence`。浏览器导出编辑前和修改 S04 一格后的完整报告；两组各 24 个最小值与变换均通过独立验证。关闭旋转和平移再导出的一组 24 个见证也通过；篡改距离会被拒绝。编辑前 S03/S04 在 2×2、1×1 的距离为 0，修改后两者恢复为正差。原有 S01/S02 等价保持。已查看修改后的 [桌面](evidence/v3-desktop.png)、[手机](evidence/v3-mobile.png)、两种设备上的报告和最大文本图。[实测数值](evidence/v3-audit-check.json)。本次测量覆盖本机 Chromium 字体与 SVG 尺寸，没有真实印刷和人眼阈值实验。

最终重新运行 V0 的 2048 组穷举、模型检查和 `python3 tests/browser.py`。原有编辑、项目往返、独立打开 SVG、手机触摸流程通过。[V3 浏览器回归](evidence/v3-browser-regression.json)。
