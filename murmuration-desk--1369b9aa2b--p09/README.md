# 暮鸟领航

黄昏，三处栖地，一小群椋鸟。你可以让它们随风前进，也可以举起高、中、低三种引鸟旗。每处旗数有限，飞过栖带时，只有处在合适高度的鸟能留下。

直接用现代浏览器打开 [index.html](index.html)。离线可玩，无需安装或联网。也可在此目录运行 `python -m http.server 8000`，然后打开 `http://localhost:8000`。三段航程各有五至七拍，任一关都可直接开始。

## 飞一程

1. 先读右侧的当前风与归巢目标。选一种旗讯，白圈、虚线与文字会即时给出下一拍的预测。随风不耗旗。
2. 点击“飞一拍”确认。鸟向右推进；高杆的高度是 2，中杆是 6，低杆是 10。0 在天空顶端，12 最接近水面。旗只影响高度相差至多 7 的鸟。
3. 当鸟群到达斜线框所在的拍数，高度也处在框内的鸟会停下。已落的鸟不再牵引同伴。末拍查看归巢数量。每关可重飞、撤回或保存文字飞行手记。
4. 页面会在本地保留各关步序与最佳归巢数。存储不可用时仍可完成当前游玩。详情可展开读出风序、栖带与当前鸟群高度。Tab 和 Enter 可走完整个流程。

| 栖地 | 风拍 | 旗数 | 目标 | 栖带 |
|---|---:|---:|---:|---|
| 青芦湾 | 5 | 3 | 6/8 | 最后一段的低芦苇 |
| 红砖水塔 | 6 | 3 | 7/8 | 先高梁，后低梁 |
| 灯船外港 | 7 | 4 | 8/9 | 先低索，后高桁 |

## 作品与机制

这是供喜欢短局推演的玩家阅读和重走的三幅黄昏版画。青芦湾教会看落点，红砖水塔把鸟分成两批，灯船外港用反向进场的第二处栖带改变策略。对称取整的离散力场读取上一拍同一快照。鸟按近邻聚集、邻鸟动向、同高避让、惯性、风和旗的合力改变高度。每拍最多移动两格。充分简化的规则便于逐鸟预见结果，不承担自然史建模用途。

重点验证旗的作用能否既足以改变结局，又能容许多条胜路。已对三个场景枚举所有不超旗额的行动序列，记录每个归巢数的频数、首个最省旗的满归路线和总胜路数。[逐关原始分布](evidence/v0-routes.json)

| 参照 | 实际查看与落实 | 范围 |
|---|---|---|
| [Craig Reynolds，Flocks, Herds, and Schools](https://www.red3d.com/cwr/papers/1987/boids.html) | 阅读作者摘要，借用局部感知合成集体行动；在前态上同时计算每只鸟 | 一维高度与固定前进，未复现连续三维 Boids |
| [Subset Games，Into the Breach](https://subsetgames.com/itb.html) | 查阅开发者公开功能介绍中预告行动的描述；预览与执行共用同一状态转移 | 仅实现短程可预测规划，无战斗系统 |
| [Cornell Lab，European Starling](https://www.allaboutbirds.org/guide/european_starling/lifehistory) 与 [Natural History Museum，Starling murmuration](https://www.nhm.ac.uk/discover/spot-a-starling-murmuration-this-winter.html) | 前者检索资料，后者阅读全文中黄昏入栖和邻近个体联动的说明，作为题材依据 | 地名、旗讯、人物及三处景观均为虚构 |

## 复现

核心验证需要 Node.js，无第三方模块。浏览器回归另需 Python、Playwright 和 Chromium。可用环境变量 `CHROMIUM` 指定可执行文件。

```sh
node tests/routes.cjs
node tests/survey.cjs
python tests/browser.py
```

[模型实测](evidence/v1-tests.txt) · [浏览器测试](evidence/v1-browser.txt) · [阶段记录](iterations.md)。源代码、关卡、文字和程序绘制的画面均为本项目原创，无外部运行时资源。授权沿用仓库既有约定。项目号 20261202-1369b9aa2b-P09，负责人 /root/p09。
