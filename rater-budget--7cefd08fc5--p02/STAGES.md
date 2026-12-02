# 版本与实验记录

## V0 · 能否把严宽度从排序误差分离

人员承诺为同一张表的两种决策提供可审计人数。技术难点是保留样本产生的负估计，并在零对象/零误差时定义分母。先写 evidence/preregistration.md。v0/probe.py 用 Fraction 做最小平衡方差分解。运行 python3 v0/probe.py 得到 evidence/v0.txt，三个人、两个评分者的加性例题在 k=1、2、4 时 G 都为 1，Φ 为 2/3、4/5、8/9。交叉相反的打分给出原始分量 −2、−2、4。任一误差超 1e-12 即推翻实现；这些例题通过。V0 只对内置矩阵演示。

## V1 · 公开算例到可交互面板

model.js 实现平衡 ANOVA 和整数面板预算，cli.js 支持任意文件。index.html、app.js、style.css 提供输入、即时报告、曲线、误差与方差审计。证据在 evidence/published-v1.json、evidence/reproduction/、evidence/desktop.png、evidence/mobile.png。独立复现用总平方和修正法和 Fraction 验证中心化计算，固定随机种子 485。运行 python3 tests/reproduce.py /tmp/rater-budget-v1 可复算共 19 个矩阵、228 行，三位小数符合公开基准且基线与 Φ 相差 0.289265。运行 node tests/boundaries.js 验证缺失格、非法目标、人数、零分母和预算边界。python3 tests/browser.py /tmp/rater-budget-v1-views 在 Chromium 上实操 1280×900 与 390×844：键盘提交 .9、24 得 4/23，切换预设、错误恢复通过。已查看两张截图，窄屏可见输入与结果，完整曲线和审计可以继续滚动。

本文的点估计对具体被抽中的评分者可能敏感。下一层应实测删除一位已观察评分者、重新拟合后人数要求怎样变化，标出只剩一人无法重估、超过预算和方差边界。这比再绘制一条类似曲线更能说明规划的脆弱性。本阶段为 V1，待独立审查后进入 V2。
